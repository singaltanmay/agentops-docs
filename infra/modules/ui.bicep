param appName string
param registryName string
param environmentName string
param location string
param tags object
@minLength(71)
@maxLength(71)
param imageDigest string
@minLength(10)
param apiBaseUrl string
@minLength(36)
@maxLength(36)
param apiAuthClientId string
param apiAuthTenantId string
@minLength(36)
@maxLength(36)
param uiAuthClientId string

resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' existing = {
  name: registryName
}
resource environment 'Microsoft.App/managedEnvironments@2025-01-01' existing = {
  name: environmentName
}
resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-${appName}'
  location: location
  tags: tags
}
var pullRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
resource pull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, identity.id, pullRole)
  scope: registry
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: pullRole
  }
}
resource app 'Microsoft.App/containerApps@2025-01-01' = {
  name: appName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${identity.id}': {}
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
        targetPort: 3000
        transport: 'http'
      }
      registries: [
        { server: registry.properties.loginServer, identity: identity.id }
      ]
    }
    template: {
      containers: [
        {
          name: 'ui'
          image: '${registry.properties.loginServer}/agentops-ui@${imageDigest}'
          resources: {
            cpu: json('0.25')
            memory: '0.5Gi'
          }
          env: [
            { name: 'API_BASE_URL', value: apiBaseUrl }
            { name: 'UI_AUTH_CLIENT_ID', value: uiAuthClientId }
            { name: 'API_AUTH_CLIENT_ID', value: apiAuthClientId }
            { name: 'API_AUTH_TENANT_ID', value: apiAuthTenantId }
          ]
          probes: [
            {
              type: 'Startup'
              httpGet: { path: '/api/config', port: 3000 }
              periodSeconds: 2
              failureThreshold: 30
            }
            {
              type: 'Readiness'
              httpGet: { path: '/api/config', port: 3000 }
              periodSeconds: 10
            }
          ]
        }
      ]
      scale: {
        minReplicas: 0
        maxReplicas: 1
        rules: [
          { name: 'http', http: { metadata: { concurrentRequests: '5' } } }
        ]
      }
    }
  }
  dependsOn: [pull]
}
output name string = app.name
output url string = 'https://${app.properties.configuration!.ingress!.fqdn!}'
