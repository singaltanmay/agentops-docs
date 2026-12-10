param name string
param location string
param tags object
param appPrincipalId string

@allowed([
  'free'
  'basic'
])
param sku string = 'free'

resource service 'Microsoft.Search/searchServices@2025-05-01' = {
  name: name
  location: location
  tags: tags
  sku: {
    name: sku
  }
  properties: {
    hostingMode: 'Default'
    computeType: 'Default'
    replicaCount: 1
    partitionCount: 1
    disableLocalAuth: true
    publicNetworkAccess: 'enabled'
    semanticSearch: 'disabled'
    encryptionWithCmk: {
      enforcement: 'Unspecified'
    }
    networkRuleSet: {
      bypass: 'None'
    }
  }
}

var indexDataReaderRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '1407120a-92aa-4202-b7e9-c0e197c71c8f')

resource appSearchReader 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(service.id, appPrincipalId, indexDataReaderRoleId)
  scope: service
  properties: {
    principalId: appPrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: indexDataReaderRoleId
  }
}

output name string = service.name
output endpoint string = 'https://${service.name}.search.windows.net'
