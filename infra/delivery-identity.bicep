targetScope = 'resourceGroup'

param location string = resourceGroup().location
param registryName string
param apiAppName string
param uiAppName string
@description('Enable only after the GitHub production environment restricts deployment to main and requires review.')
param enableFederation bool = false

resource identity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-agentops-github-delivery'
  location: location
}
resource federation 'Microsoft.ManagedIdentity/userAssignedIdentities/federatedIdentityCredentials@2023-01-31' = if (enableFederation) {
  parent: identity
  name: 'github-production'
  properties: {
    issuer: 'https://token.actions.githubusercontent.com'
    subject: 'repo:singaltanmay/agentops-docs:environment:production'
    audiences: ['api://AzureADTokenExchange']
  }
}
resource registry 'Microsoft.ContainerRegistry/registries@2025-04-01' existing = {
  name: registryName
}
resource api 'Microsoft.App/containerApps@2025-01-01' existing = {
  name: apiAppName
}
resource ui 'Microsoft.App/containerApps@2025-01-01' existing = {
  name: uiAppName
}
var tasksRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', 'fb382eab-e894-4461-af04-94435c366c3f')
var appsRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '358470bc-b998-42bd-ab17-a7e34c199c0f')
resource buildRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, identity.id, tasksRole)
  scope: registry
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: tasksRole
  }
}
resource apiRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(api.id, identity.id, appsRole)
  scope: api
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: appsRole
  }
}
resource uiRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(ui.id, identity.id, appsRole)
  scope: ui
  properties: {
    principalId: identity.properties.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: appsRole
  }
}
output clientId string = identity.properties.clientId
output principalId string = identity.properties.principalId
output tenantId string = subscription().tenantId
output subscriptionId string = subscription().subscriptionId
