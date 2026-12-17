targetScope = 'resourceGroup'

param location string = resourceGroup().location

@minLength(2)
@maxLength(8)
param environmentName string = 'dev'

@allowed([
  'Standard_LRS'
])
param storageSku string = 'Standard_LRS'

@allowed([
  'standard'
])
param keyVaultSku string = 'standard'

@allowed([
  'PerGB2018'
])
param logAnalyticsSku string = 'PerGB2018'

@allowed([
  'free'
  'basic'
])
param searchSku string = 'basic'

param openAiLocation string = 'eastus'

@minValue(10)
@maxValue(30)
param chatCapacity int = 10

@minValue(10)
@maxValue(30)
param embeddingCapacity int = 10

@description('Optional signed-in developer user object ID for local OpenAI calls and vault metadata verification.')
param developerPrincipalId string = ''

@description('Opt-in paid hosting. Requires explicit cost approval; false does not remove existing hosting under incremental deployment.')
param deployHosting bool = false

@description('Fallback source IPv4 address without a CIDR suffix. Used as /32 unless dynamic ingress and the JWT gate are explicitly enabled.')
param allowedIngressIpv4 string = ''

@description('ACR sha256 digest for agentops-api. Empty bootstraps hosting without creating/updating the app.')
param appImageDigest string = ''

@description('Optional Entra API audience client ID. Requires the JWT-capable application image and user consent.')
param apiAuthClientId string = ''

@description('Open dynamic-network ingress only after deploying and verifying the Entra JWT gate. Default false retains /32 ingress.')
param allowDynamicClientIngress bool = false

@description('Explicit retrieval configuration; leave empty until a measured decision or approved provisional deployment.')
param ragIndexName string = ''
@allowed(['', 'vector', 'bm25', 'hybrid', 'semantic'])
param ragMode string = ''
@minValue(1)
@maxValue(10)
param ragTopK int = 5

@description('Optional CI smoke identity; both IDs and an Entra SmokeTest.Run application-role assignment are required.')
param smokeClientId string = ''
param smokePrincipalId string = ''

@description('Opt-in UI image sha256 digest. Requires paid-hosting approval and a registered SPA redirect URI.')
param uiImageDigest string = ''
param uiAuthClientId string = ''

var suffix = uniqueString(resourceGroup().id, environmentName)
var tags = {
  project: 'agentops'
  environment: environmentName
}

resource appIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-agentops-${environmentName}-${suffix}'
  location: location
  tags: tags
}

module storage 'modules/storage.bicep' = {
  name: 'storage'
  params: {
    name: 'st${suffix}'
    location: location
    sku: storageSku
    appPrincipalId: appIdentity.properties.principalId
    tags: tags
  }
}

module keyVault 'modules/key-vault.bicep' = {
  name: 'key-vault'
  params: {
    name: 'kv-${suffix}'
    location: location
    sku: keyVaultSku
    developerPrincipalId: developerPrincipalId
    tags: tags
  }
}

module monitoring 'modules/monitoring.bicep' = {
  name: 'monitoring'
  params: {
    workspaceName: 'log-agentops-${environmentName}-${suffix}'
    applicationInsightsName: 'appi-agentops-${environmentName}-${suffix}'
    location: location
    workspaceSku: logAnalyticsSku
    tags: tags
  }
}

module search 'modules/search.bicep' = {
  name: 'search'
  params: {
    name: 'srch-agentops-${environmentName}-${searchSku}-${suffix}'
    location: location
    sku: searchSku
    appPrincipalId: appIdentity.properties.principalId
    tags: tags
  }
}

module openAi 'modules/openai.bicep' = {
  name: 'openai'
  params: {
    name: 'aoai-agentops-${environmentName}-${suffix}'
    location: openAiLocation
    chatCapacity: chatCapacity
    embeddingCapacity: embeddingCapacity
    appPrincipalId: appIdentity.properties.principalId
    developerPrincipalId: developerPrincipalId
    tags: tags
  }
}

module hosting 'modules/hosting.bicep' = if (deployHosting) {
  name: 'hosting'
  params: {
    registryName: 'acr${suffix}'
    environmentName: 'cae-agentops-${environmentName}-${suffix}'
    appName: 'ca-agentops-${environmentName}-${suffix}'
    location: location
    tags: tags
    appIdentityResourceId: appIdentity.id
    appPrincipalId: appIdentity.properties.principalId
    appClientId: appIdentity.properties.clientId
    workspaceName: monitoring.outputs.workspaceName
    applicationInsightsName: monitoring.outputs.applicationInsightsName
    openAiEndpoint: openAi.outputs.endpoint
    chatDeploymentName: openAi.outputs.chatDeploymentName
    allowedIngressIpv4: allowedIngressIpv4
    imageDigest: appImageDigest
    apiAuthClientId: apiAuthClientId
    apiAuthTenantId: subscription().tenantId
    apiAuthAllowedUserId: developerPrincipalId
    allowDynamicClientIngress: allowDynamicClientIngress
    searchEndpoint: search.outputs.endpoint
    ragIndexName: ragIndexName
    ragMode: ragMode
    ragTopK: ragTopK
    storageEndpoint: 'https://${storage.outputs.name}.blob.${environment().suffixes.storage}'
    smokeClientId: smokeClientId
    smokePrincipalId: smokePrincipalId
  }
}

module ui 'modules/ui.bicep' = if (deployHosting && !empty(uiImageDigest)) {
  name: 'ui'
  params: {
    appName: 'ca-agentops-ui-${environmentName}-${suffix}'
    registryName: 'acr${suffix}'
    environmentName: 'cae-agentops-${environmentName}-${suffix}'
    location: location
    tags: tags
    imageDigest: uiImageDigest
    apiBaseUrl: hosting!.outputs.appUrl
    apiAuthClientId: apiAuthClientId
    apiAuthTenantId: subscription().tenantId
    uiAuthClientId: uiAuthClientId
  }
}

output storageAccountName string = storage.outputs.name
output corpusContainerName string = storage.outputs.containerName
output keyVaultName string = keyVault.outputs.name
output logAnalyticsWorkspaceName string = monitoring.outputs.workspaceName
output applicationInsightsName string = monitoring.outputs.applicationInsightsName
output searchServiceName string = search.outputs.name
output searchEndpoint string = search.outputs.endpoint
output openAiAccountName string = openAi.outputs.name
output openAiEndpoint string = openAi.outputs.endpoint
output chatDeploymentName string = openAi.outputs.chatDeploymentName
output embeddingDeploymentName string = openAi.outputs.embeddingDeploymentName
output appIdentityResourceId string = appIdentity.id
output appIdentityClientId string = appIdentity.properties.clientId
output appIdentityPrincipalId string = appIdentity.properties.principalId
output hostingEnabled bool = deployHosting
output containerRegistryName string = deployHosting ? hosting!.outputs.registryResourceName : ''
output containerEnvironmentName string = deployHosting ? hosting!.outputs.environmentResourceName : ''
output containerAppName string = deployHosting ? hosting!.outputs.appResourceName : ''
output containerAppUrl string = deployHosting ? hosting!.outputs.appUrl : ''
output telemetryRoleAssignmentId string = deployHosting ? hosting!.outputs.telemetryRoleAssignmentId : ''
output uiAppUrl string = deployHosting && !empty(uiImageDigest) ? ui!.outputs.url : ''
