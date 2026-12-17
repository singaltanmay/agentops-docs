param registryName string
param environmentName string
param appName string
param location string
param tags object
param appIdentityResourceId string
param appPrincipalId string
param appClientId string
param workspaceName string
param applicationInsightsName string
param openAiEndpoint string
param chatDeploymentName string

@minLength(7)
@maxLength(15)
@description('Approved single IPv4 address. A /32 suffix is fixed below, not caller-configurable.')
param allowedIngressIpv4 string

@maxLength(71)
@description('sha256 digest from the registry; empty is the infrastructure-only bootstrap stage.')
param imageDigest string = ''

param apiAuthClientId string = ''
param apiAuthTenantId string
param apiAuthAllowedUserId string
param allowDynamicClientIngress bool = false

param searchEndpoint string = ''
param ragIndexName string = ''
param ragMode string = ''
param ragTopK int = 5
param storageEndpoint string = ''
param smokeClientId string = ''
param smokePrincipalId string = ''

var sourceAllowRules = [
  {
    name: 'approved-network'
    ipAddressRange: '${allowedIngressIpv4}/32'
    action: 'Allow'
  }
]

var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
var telemetryRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '3913510d-42f4-4e42-8a64-420c390055eb')

resource workspace 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: workspaceName
}

resource insights 'Microsoft.Insights/components@2020-02-02' existing = {
  name: applicationInsightsName
}

var inferenceEnvironment = [
  {
    name: 'AZURE_OPENAI_ENDPOINT'
    value: openAiEndpoint
  }
  {
    name: 'AZURE_OPENAI_CHAT_DEPLOYMENT'
    value: chatDeploymentName
  }
  {
    name: 'AZURE_TOKEN_CREDENTIALS'
    value: 'ManagedIdentityCredential'
  }
  {
    name: 'AZURE_CLIENT_ID'
    value: appClientId
  }
  {
    name: 'APPLICATIONINSIGHTS_CONNECTION_STRING'
    value: insights.properties.ConnectionString
  }
]

var authenticationEnvironment = !empty(apiAuthClientId) ? [
  {
    name: 'API_AUTH_CLIENT_ID'
    value: apiAuthClientId
  }
  {
    name: 'API_AUTH_TENANT_ID'
    value: apiAuthTenantId
  }
  {
    name: 'API_AUTH_ALLOWED_USER_ID'
    value: apiAuthAllowedUserId
  }
] : []

var ragEnvironment = !empty(ragIndexName) ? [
  { name: 'AZURE_SEARCH_ENDPOINT', value: searchEndpoint }
  { name: 'AZURE_SEARCH_INDEX', value: ragIndexName }
  { name: 'RAG_MODE', value: ragMode }
  { name: 'RAG_TOP_K', value: string(ragTopK) }
  { name: 'AZURE_OPENAI_EMBEDDING_DEPLOYMENT', value: 'text-embedding-3-small' }
  { name: 'RAG_VECTOR_DIMENSIONS', value: '1536' }
  { name: 'FEEDBACK_STORAGE_ENDPOINT', value: storageEndpoint }
] : []

var smokeEnvironment = !empty(smokeClientId) || !empty(smokePrincipalId) ? [
  { name: 'API_AUTH_SMOKE_CLIENT_ID', value: smokeClientId }
  { name: 'API_AUTH_SMOKE_PRINCIPAL_ID', value: smokePrincipalId }
] : []

resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' = {
  name: registryName
  location: location
  tags: tags
  sku: {
    name: 'Basic'
  }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false
    publicNetworkAccess: 'Enabled'
    policies: {
      azureADAuthenticationAsArmPolicy: {
        status: 'enabled'
      }
    }
  }
}

resource registryPull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, appPrincipalId, acrPullRoleId)
  scope: registry
  properties: {
    principalId: appPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: acrPullRoleId
  }
}

resource telemetryPublisher 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(insights.id, appPrincipalId, telemetryRoleId)
  scope: insights
  properties: {
    principalId: appPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: telemetryRoleId
  }
}

resource environment 'Microsoft.App/managedEnvironments@2025-01-01' = {
  name: environmentName
  location: location
  tags: tags
  properties: {
    appLogsConfiguration: {
      destination: 'azure-monitor'
    }
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    zoneRedundant: false
  }
}

resource environmentDiagnostics 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  name: 'workspace-logs'
  scope: environment
  properties: {
    workspaceId: workspace.id
    logAnalyticsDestinationType: 'Dedicated'
    logs: [
      {
        category: 'ContainerAppConsoleLogs'
        enabled: true
      }
      {
        category: 'ContainerAppSystemLogs'
        enabled: true
      }
      {
        category: 'ContainerAppHTTPLogs'
        enabled: true
      }
    ]
  }
}

resource containerApp 'Microsoft.App/containerApps@2025-01-01' = if (!empty(imageDigest)) {
  name: appName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${appIdentityResourceId}': {}
    }
  }
  properties: {
    environmentId: environment.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        allowInsecure: false
        targetPort: 8000
        transport: 'http'
        ipSecurityRestrictions: allowDynamicClientIngress && !empty(apiAuthClientId) ? [] : sourceAllowRules
      }
      registries: [
        {
          server: registry.properties.loginServer
          identity: appIdentityResourceId
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'api'
          image: '${registry.properties.loginServer}/agentops-api@${imageDigest}'
          resources: {
            // Bicep uses json() for fractional CPU values.
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: concat(inferenceEnvironment, authenticationEnvironment, ragEnvironment, smokeEnvironment)
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/health'
                port: 8000
              }
              periodSeconds: 2
              failureThreshold: 30
              timeoutSeconds: 2
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/health'
                port: 8000
              }
              periodSeconds: 10
              timeoutSeconds: 2
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/health'
                port: 8000
              }
              periodSeconds: 30
              timeoutSeconds: 2
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1
        rules: [
          {
            name: 'http'
            http: {
              metadata: {
                concurrentRequests: '1'
              }
            }
          }
        ]
      }
    }
  }
  dependsOn: [
    registryPull
    telemetryPublisher
  ]
}

output registryResourceName string = registry.name
output environmentResourceName string = environment.name
output appResourceName string = appName
output telemetryRoleAssignmentId string = telemetryPublisher.id
output appUrl string = empty(imageDigest) ? '' : 'https://${containerApp!.properties.configuration!.ingress!.fqdn!}'
