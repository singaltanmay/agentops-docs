param name string
param location string
param tags object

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

output name string = service.name
output endpoint string = 'https://${service.name}.search.windows.net'
