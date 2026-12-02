param sites_app_sdl_prod_1_name string = 'app-sdl-prod-1'
param sites_app_sdl_internal_01_name string = 'app-sdl-internal-01'
param vaults_kv_sdl_prod_01_name string = 'kv-sdl-prod-01'
param connections_sdl_con_01_name string = 'sdl-con-01'
param serverfarms_asp_sdl_prod_1_name string = 'asp-sdl-prod-1'
param publicIPAddresses_vpn_pip_name string = 'vpn-pip'
param virtualMachines_test_vm_01_name string = 'test-vm-01'
param storageAccounts_stsdlprod01_name string = 'stsdlprod01'
param components_appi_sdl_prod_01_name string = 'appi-sdl-prod-01'
param localNetworkGateways_lng_gw_01_name string = 'lng-gw-01'
param networkInterfaces_test_vm_01998_name string = 'test-vm-01998'
param virtualNetworks_vnet_sdl_prod_1_name string = 'vnet-sdl-prod-1'
param privateDnsZones_cryptiq_internal_name string = 'cryptiq.internal'
param virtualNetworkGateways_vpn_gw_01_name string = 'vpn-gw-01'
param privateEndpoints_pe_sdl_internal_01_name string = 'pe-sdl-internal-01'
param networkSecurityGroups_test_vm_01_nsg_name string = 'test-vm-01-nsg'
param workspaces_law_sdl_prod_01_name string = 'law-sdl-prod-01'
param flexibleServers_psql_sdl_prod_019_name string = 'psql-sdl-prod-019'
param privateDnsZones_privatelink_azurewebsites_net_name string = 'privatelink.azurewebsites.net'
param actionGroups_Application_Insights_Smart_Detection_name string = 'Application Insights Smart Detection'
param privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name string = 'psql-sdl-prod-019.private.postgres.database.azure.com'

resource actionGroups_Application_Insights_Smart_Detection_name_resource 'microsoft.insights/actionGroups@2024-10-01-preview' = {
  name: actionGroups_Application_Insights_Smart_Detection_name
  location: 'Global'
  properties: {
    groupShortName: 'SmartDetect'
    enabled: true
    emailReceivers: []
    smsReceivers: []
    webhookReceivers: []
    eventHubReceivers: []
    itsmReceivers: []
    azureAppPushReceivers: []
    automationRunbookReceivers: []
    voiceReceivers: []
    logicAppReceivers: []
    azureFunctionReceivers: []
    armRoleReceivers: [
      {
        name: 'Monitoring Contributor'
        roleId: '749f88d5-cbae-40b8-bcfc-e573ddc772fa'
        useCommonAlertSchema: true
      }
      {
        name: 'Monitoring Reader'
        roleId: '43d0d8ad-25c7-4714-9337-8ba259a9fe05'
        useCommonAlertSchema: true
      }
    ]
  }
}

resource vaults_kv_sdl_prod_01_name_resource 'Microsoft.KeyVault/vaults@2026-03-01-preview' = {
  name: vaults_kv_sdl_prod_01_name
  location: 'westus3'
  properties: {
    sku: {
      family: 'A'
      name: 'Standard'
    }
    tenantId: '4ca4bbcb-9757-4524-9080-596f4744d11a'
    networkAcls: {
      bypass: 'None'
      defaultAction: 'Allow'
      ipRules: []
      virtualNetworkRules: []
    }
    accessPolicies: []
    enabledForDeployment: false
    enabledForDiskEncryption: false
    enabledForTemplateDeployment: false
    enableSoftDelete: true
    softDeleteRetentionInDays: 90
    enableRbacAuthorization: true
    vaultUri: 'https://${vaults_kv_sdl_prod_01_name}.vault.azure.net/'
    provisioningState: 'Succeeded'
    publicNetworkAccess: 'Enabled'
  }
}

resource localNetworkGateways_lng_gw_01_name_resource 'Microsoft.Network/localNetworkGateways@2025-09-01' = {
  name: localNetworkGateways_lng_gw_01_name
  location: 'westus3'
  properties: {
    localNetworkAddressSpace: {
      addressPrefixes: [
        '10.1.1.0/24'
        '10.2.2.0/24'
      ]
    }
    gatewayIpAddress: '39.34.132.94'
  }
}

resource networkSecurityGroups_test_vm_01_nsg_name_resource 'Microsoft.Network/networkSecurityGroups@2025-09-01' = {
  name: networkSecurityGroups_test_vm_01_nsg_name
  location: 'westus3'
  properties: {
    securityRules: [
      {
        name: 'RDP'
        id: networkSecurityGroups_test_vm_01_nsg_name_RDP.id
        properties: {
          sourcePortRange: '*'
          destinationPortRange: '3389'
          sourceAddressPrefix: '*'
          destinationAddressPrefix: '*'
          priority: 300
          protocol: 'Tcp'
          access: 'Allow'
          direction: 'Inbound'
          sourcePortRanges: []
          destinationPortRanges: []
          sourceAddressPrefixes: []
          destinationAddressPrefixes: []
        }
      }
      {
        name: 'ICMP_ALLOW'
        id: networkSecurityGroups_test_vm_01_nsg_name_ICMP_ALLOW.id
        properties: {
          sourcePortRange: '*'
          destinationPortRange: '*'
          sourceAddressPrefix: '10.1.1.0/24'
          destinationAddressPrefix: '*'
          priority: 310
          protocol: 'ICMP'
          access: 'Allow'
          direction: 'Inbound'
          sourcePortRanges: []
          destinationPortRanges: []
          sourceAddressPrefixes: []
          destinationAddressPrefixes: []
        }
      }
      {
        name: 'ICMP_ALLOW_OUT'
        id: networkSecurityGroups_test_vm_01_nsg_name_ICMP_ALLOW_OUT.id
        properties: {
          sourcePortRange: '*'
          destinationPortRange: '*'
          sourceAddressPrefix: '*'
          destinationAddressPrefix: '10.1.1.0/24'
          priority: 320
          protocol: 'ICMP'
          access: 'Allow'
          direction: 'Outbound'
          sourcePortRanges: []
          destinationPortRanges: []
          sourceAddressPrefixes: []
          destinationAddressPrefixes: []
        }
      }
    ]
  }
}

resource privateDnsZones_cryptiq_internal_name_resource 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: privateDnsZones_cryptiq_internal_name
  location: 'global'
  properties: {}
}

resource privateDnsZones_privatelink_azurewebsites_net_name_resource 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: privateDnsZones_privatelink_azurewebsites_net_name
  location: 'global'
  properties: {}
}

resource privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_resource 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name
  location: 'global'
  properties: {}
}

resource publicIPAddresses_vpn_pip_name_resource 'Microsoft.Network/publicIPAddresses@2025-09-01' = {
  name: publicIPAddresses_vpn_pip_name
  location: 'westus3'
  sku: {
    name: 'Standard'
    tier: 'Regional'
  }
  zones: [
    '1'
    '2'
    '3'
  ]
  properties: {
    ipAddress: '20.171.163.161'
    publicIPAddressVersion: 'IPv4'
    publicIPAllocationMethod: 'Static'
    idleTimeoutInMinutes: 4
    ipTags: []
  }
}

resource virtualNetworks_vnet_sdl_prod_1_name_resource 'Microsoft.Network/virtualNetworks@2025-09-01' = {
  name: virtualNetworks_vnet_sdl_prod_1_name
  location: 'westus3'
  properties: {
    addressSpace: {
      addressPrefixes: [
        '10.10.0.0/22'
      ]
    }
    encryption: {
      enabled: false
      enforcement: 'AllowUnencrypted'
    }
    privateEndpointVNetPolicies: 'Disabled'
    subnets: [
      {
        name: 'GatewaySubnet'
        id: virtualNetworks_vnet_sdl_prod_1_name_GatewaySubnet.id
        properties: {
          addressPrefixes: [
            '10.10.0.0/27'
          ]
          delegations: []
          privateEndpointNetworkPolicies: 'Disabled'
          privateLinkServiceNetworkPolicies: 'Enabled'
        }
      }
      {
        name: 'snet-app'
        id: virtualNetworks_vnet_sdl_prod_1_name_snet_app.id
        properties: {
          addressPrefixes: [
            '10.10.1.0/24'
          ]
          delegations: []
          privateEndpointNetworkPolicies: 'Disabled'
          privateLinkServiceNetworkPolicies: 'Enabled'
        }
      }
      {
        name: 'snet-appsvc'
        id: virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id
        properties: {
          addressPrefixes: [
            '10.10.3.0/26'
          ]
          delegations: [
            {
              name: 'Microsoft.Web/serverFarms'
              id: '${virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id}/delegations/Microsoft.Web/serverFarms'
              properties: {
                serviceName: 'Microsoft.Web/serverFarms'
              }
              type: 'Microsoft.Network/virtualNetworks/subnets/delegations'
            }
          ]
          privateEndpointNetworkPolicies: 'Disabled'
          privateLinkServiceNetworkPolicies: 'Enabled'
        }
      }
      {
        name: 'snet-data'
        id: virtualNetworks_vnet_sdl_prod_1_name_snet_data.id
        properties: {
          addressPrefixes: [
            '10.10.2.0/26'
          ]
          serviceEndpoints: [
            {
              service: 'Microsoft.Storage'
              locations: [
                'westus3'
                'eastus'
              ]
            }
          ]
          delegations: [
            {
              name: 'dlg-Microsoft.DBforPostgreSQL-flexibleServers'
              id: '${virtualNetworks_vnet_sdl_prod_1_name_snet_data.id}/delegations/dlg-Microsoft.DBforPostgreSQL-flexibleServers'
              properties: {
                serviceName: 'Microsoft.DBforPostgreSQL/flexibleServers'
              }
              type: 'Microsoft.Network/virtualNetworks/subnets/delegations'
            }
          ]
          privateEndpointNetworkPolicies: 'Disabled'
          privateLinkServiceNetworkPolicies: 'Enabled'
        }
      }
    ]
    virtualNetworkPeerings: []
    enableDdosProtection: false
  }
}

resource workspaces_law_sdl_prod_01_name_resource 'Microsoft.OperationalInsights/workspaces@2026-03-01' = {
  name: workspaces_law_sdl_prod_01_name
  location: 'westus3'
  properties: {
    sku: {
      name: 'pergb2018'
    }
    retentionInDays: 30
    features: {
      legacy: 0
      searchVersion: 1
      enableLogAccessUsingOnlyResourcePermissions: true
    }
    workspaceCapping: {
      dailyQuotaGb: json('-1')
    }
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

resource storageAccounts_stsdlprod01_name_resource 'Microsoft.Storage/storageAccounts@2026-06-01' = {
  name: storageAccounts_stsdlprod01_name
  location: 'westus3'
  sku: {
    name: 'Standard_LRS'
    tier: 'Standard'
  }
  kind: 'StorageV2'
  properties: {
    allowCrossTenantDelegationSas: false
    dualStackEndpointPreference: {
      publishIpv6Endpoint: false
    }
    dnsEndpointType: 'Standard'
    defaultToOAuthAuthentication: true
    publicNetworkAccess: 'Enabled'
    allowCrossTenantReplication: false
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    allowSharedKeyAccess: true
    networkAcls: {
      ipv6Rules: []
      bypass: 'AzureServices'
      virtualNetworkRules: []
      ipRules: []
      defaultAction: 'Allow'
    }
    supportsHttpsTrafficOnly: true
    encryption: {
      requireInfrastructureEncryption: false
      services: {
        file: {
          keyType: 'Account'
          enabled: true
        }
        blob: {
          keyType: 'Account'
          enabled: true
        }
      }
      keySource: 'Microsoft.Storage'
    }
    accessTier: 'Hot'
  }
}

resource serverfarms_asp_sdl_prod_1_name_resource 'Microsoft.Web/serverfarms@2024-11-01' = {
  name: serverfarms_asp_sdl_prod_1_name
  location: 'West US 3'
  sku: {
    name: 'B1'
    tier: 'Basic'
    size: 'B1'
    family: 'B'
    capacity: 1
  }
  kind: 'linux'
  properties: {
    perSiteScaling: false
    elasticScaleEnabled: false
    maximumElasticWorkerCount: 1
    isSpot: false
    reserved: true
    isXenon: false
    hyperV: false
    targetWorkerCount: 0
    targetWorkerSizeId: 0
    zoneRedundant: false
    asyncScalingEnabled: false
  }
}

resource virtualMachines_test_vm_01_name_resource 'Microsoft.Compute/virtualMachines@2026-04-01' = {
  name: virtualMachines_test_vm_01_name
  location: 'westus3'
  properties: {
    hardwareProfile: {
      vmSize: 'Standard_D2lds_v7'
    }
    additionalCapabilities: {
      hibernationEnabled: false
    }
    storageProfile: {
      imageReference: {
        publisher: 'microsoftwindowsserver'
        offer: 'windowsserver2022'
        sku: '2022-datacenter-g2'
        version: 'latest'
      }
      osDisk: {
        osType: 'Windows'
        name: '${virtualMachines_test_vm_01_name}_OsDisk_1_c64d3b32d758457da06550363491b7ba'
        createOption: 'FromImage'
        caching: 'ReadWrite'
        managedDisk: {
          id: resourceId(
            'Microsoft.Compute/disks',
            '${virtualMachines_test_vm_01_name}_OsDisk_1_c64d3b32d758457da06550363491b7ba'
          )
        }
        deleteOption: 'Delete'
      }
      dataDisks: []
      diskControllerType: 'NVMe'
    }
    osProfile: {
      computerName: virtualMachines_test_vm_01_name
      windowsConfiguration: {
        provisionVMAgent: true
        enableAutomaticUpdates: true
        patchSettings: {
          patchMode: 'AutomaticByOS'
          assessmentMode: 'ImageDefault'
          enableHotpatching: false
        }
      }
      secrets: []
      allowExtensionOperations: true
      requireGuestProvisionSignal: true
      adminUsername: 'azuser'
    }
    securityProfile: {
      securityType: 'Standard'
    }
    networkProfile: {
      networkInterfaces: [
        {
          id: networkInterfaces_test_vm_01998_name_resource.id
          properties: {
            deleteOption: 'Detach'
          }
        }
      ]
    }
    diagnosticsProfile: {
      bootDiagnostics: {
        enabled: true
      }
    }
  }
}

resource flexibleServers_psql_sdl_prod_019_name_Default 'Microsoft.DBforPostgreSQL/flexibleServers/advancedThreatProtectionSettings@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'Default'
  properties: {
    state: 'Disabled'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_backup_639315902221436158 'Microsoft.DBforPostgreSQL/flexibleServers/backups@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'backup_639315902221436158'
}

resource flexibleServers_psql_sdl_prod_019_name_backup_639316766107240630 'Microsoft.DBforPostgreSQL/flexibleServers/backups@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'backup_639316766107240630'
}

resource flexibleServers_psql_sdl_prod_019_name_backup_639318100352911189 'Microsoft.DBforPostgreSQL/flexibleServers/backups@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'backup_639318100352911189'
}

resource flexibleServers_psql_sdl_prod_019_name_allow_alter_system 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'allow_alter_system'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_allow_in_place_tablespaces 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'allow_in_place_tablespaces'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_allow_system_table_mods 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'allow_system_table_mods'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_algorithm 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.algorithm'
  properties: {
    value: 'sha256'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_k_anonymity_provider 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.k_anonymity_provider'
  properties: {
    value: 'k_anonymity'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_masking_policies 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.masking_policies'
  properties: {
    value: 'anon'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_maskschema 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.maskschema'
  properties: {
    value: 'mask'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_privacy_by_default 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.privacy_by_default'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_restrict_to_trusted_schemas 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.restrict_to_trusted_schemas'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_salt 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.salt'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_sourceschema 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.sourceschema'
  properties: {
    value: 'public'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_strict_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.strict_mode'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_anon_transparent_dynamic_masking 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'anon.transparent_dynamic_masking'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_application_name 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'application_name'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_archive_cleanup_command 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'archive_cleanup_command'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_archive_command 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'archive_command'
  properties: {
    value: 'BlobLogUpload.sh %f %p'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_archive_library 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'archive_library'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_archive_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'archive_mode'
  properties: {
    value: 'always'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_archive_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'archive_timeout'
  properties: {
    value: '300'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_array_nulls 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'array_nulls'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_authentication_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'authentication_timeout'
  properties: {
    value: '30'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_analyze 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_analyze'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_buffers'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_format 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_format'
  properties: {
    value: 'text'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_level 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_level'
  properties: {
    value: 'log'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_min_duration 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_min_duration'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_nested_statements 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_nested_statements'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_parameter_max_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_parameter_max_length'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_settings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_settings'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_timing 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_timing'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_triggers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_triggers'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_verbose 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_verbose'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_log_wal 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.log_wal'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_auto_explain_sample_rate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'auto_explain.sample_rate'
  properties: {
    value: '1.0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_analyze_scale_factor 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_analyze_scale_factor'
  properties: {
    value: '0.1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_analyze_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_analyze_threshold'
  properties: {
    value: '50'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_freeze_max_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_freeze_max_age'
  properties: {
    value: '200000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_max_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_max_workers'
  properties: {
    value: '3'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_multixact_freeze_max_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_multixact_freeze_max_age'
  properties: {
    value: '400000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_naptime 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_naptime'
  properties: {
    value: '60'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_cost_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_cost_delay'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_cost_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_cost_limit'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_insert_scale_factor 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_insert_scale_factor'
  properties: {
    value: '0.2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_insert_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_insert_threshold'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_max_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_max_threshold'
  properties: {
    value: '100000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_scale_factor 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_scale_factor'
  properties: {
    value: '0.2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_vacuum_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_vacuum_threshold'
  properties: {
    value: '50'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_work_mem 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_work_mem'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_autovacuum_worker_slots 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'autovacuum_worker_slots'
  properties: {
    value: '16'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_accepted_password_auth_method 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.accepted_password_auth_method'
  properties: {
    value: 'md5,scram-sha-256'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_enable_temp_tablespaces_on_local_ssd 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.enable_temp_tablespaces_on_local_ssd'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_extensions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.extensions'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_fabric_mirror_enabled 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.fabric_mirror_enabled'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_migration_copy_with_binary 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.migration_copy_with_binary'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_migration_skip_analyze 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.migration_skip_analyze'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_migration_skip_extensions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.migration_skip_extensions'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_migration_skip_large_objects 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.migration_skip_large_objects'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_migration_skip_role_user 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.migration_skip_role_user'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_migration_table_split_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure.migration_table_split_size'
  properties: {
    value: '20480'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_change_batch_buffer_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.change_batch_buffer_size'
  properties: {
    value: '16'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_change_batch_export_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.change_batch_export_timeout'
  properties: {
    value: '30'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_max_fabric_mirrors 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.max_fabric_mirrors'
  properties: {
    value: '3'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_max_snapshot_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.max_snapshot_workers'
  properties: {
    value: '3'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_onelake_buffer_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.onelake_buffer_size'
  properties: {
    value: '100'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_onelake_use_workspace_dns 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.onelake_use_workspace_dns'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_parquet_compression 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.parquet_compression'
  properties: {
    value: 'zstd'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_snapshot_buffer_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.snapshot_buffer_size'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_cdc_snapshot_export_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_cdc.snapshot_export_timeout'
  properties: {
    value: '180'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_backend_flush_after 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'backend_flush_after'
  properties: {
    value: '256'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_backslash_quote 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'backslash_quote'
  properties: {
    value: 'safe_encoding'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_backtrace_functions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'backtrace_functions'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bgwriter_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bgwriter_delay'
  properties: {
    value: '20'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bgwriter_flush_after 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bgwriter_flush_after'
  properties: {
    value: '64'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bgwriter_lru_maxpages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bgwriter_lru_maxpages'
  properties: {
    value: '100'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bgwriter_lru_multiplier 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bgwriter_lru_multiplier'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_block_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'block_size'
  properties: {
    value: '8192'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bonjour 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bonjour'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bonjour_name 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bonjour_name'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_bytea_output 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'bytea_output'
  properties: {
    value: 'hex'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_check_function_bodies 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'check_function_bodies'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_checkpoint_completion_target 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'checkpoint_completion_target'
  properties: {
    value: '0.9'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_checkpoint_flush_after 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'checkpoint_flush_after'
  properties: {
    value: '32'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_checkpoint_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'checkpoint_timeout'
  properties: {
    value: '600'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_checkpoint_warning 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'checkpoint_warning'
  properties: {
    value: '30'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_client_connection_check_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'client_connection_check_interval'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_client_encoding 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'client_encoding'
  properties: {
    value: 'UTF8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_client_min_messages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'client_min_messages'
  properties: {
    value: 'notice'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cluster_name 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cluster_name'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_commit_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'commit_delay'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_commit_siblings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'commit_siblings'
  properties: {
    value: '5'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_commit_timestamp_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'commit_timestamp_buffers'
  properties: {
    value: '32'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_compute_query_id 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'compute_query_id'
  properties: {
    value: 'auto'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_config_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'config_file'
  properties: {
    value: '/datadrive/pg/data/postgresql.conf'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_constraint_exclusion 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'constraint_exclusion'
  properties: {
    value: 'partition'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cpu_index_tuple_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cpu_index_tuple_cost'
  properties: {
    value: '0.005'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cpu_operator_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cpu_operator_cost'
  properties: {
    value: '0.0025'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cpu_tuple_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cpu_tuple_cost'
  properties: {
    value: '0.01'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_createrole_self_grant 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'createrole_self_grant'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_auth_delay_ms 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.auth_delay_ms'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_auth_failure_cache_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.auth_failure_cache_size'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_encrypted_password_allowed 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.encrypted_password_allowed'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_history_max_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.history_max_size'
  properties: {
    value: '65535'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_max_auth_failure 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.max_auth_failure'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_no_password_logging 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.no_password_logging'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_contain 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_contain'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_contain_username 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_contain_username'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_ignore_case 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_ignore_case'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_min_digit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_min_digit'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_min_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_min_length'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_min_lower 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_min_lower'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_min_repeat 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_min_repeat'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_min_special 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_min_special'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_min_upper 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_min_upper'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_not_contain 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_not_contain'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_reuse_history 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_reuse_history'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_reuse_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_reuse_interval'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_valid_max 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_valid_max'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_password_valid_until 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.password_valid_until'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_reset_superuser 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.reset_superuser'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_contain 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_contain'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_contain_password 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_contain_password'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_ignore_case 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_ignore_case'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_min_digit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_min_digit'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_min_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_min_length'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_min_lower 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_min_lower'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_min_repeat 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_min_repeat'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_min_special 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_min_special'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_min_upper 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_min_upper'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_username_not_contain 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.username_not_contain'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_whitelist 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.whitelist'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_credcheck_whitelist_auth_failure 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'credcheck.whitelist_auth_failure'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_database_name 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.database_name'
  properties: {
    value: 'postgres'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_enable_superuser_jobs 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.enable_superuser_jobs'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_host 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.host'
  properties: {
    value: '/tmp'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_launch_active_jobs 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.launch_active_jobs'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_log_min_messages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.log_min_messages'
  properties: {
    value: 'warning'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_log_run 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.log_run'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_log_statement 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.log_statement'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_max_running_jobs 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.max_running_jobs'
  properties: {
    value: '25'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_timezone 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.timezone'
  properties: {
    value: 'GMT'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cron_use_background_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cron.use_background_workers'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_cursor_tuple_fraction 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'cursor_tuple_fraction'
  properties: {
    value: '0.1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_data_checksums 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'data_checksums'
  properties: {
    value: 'on'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_data_directory 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'data_directory'
  properties: {
    value: '/datadrive/pg/data'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_data_directory_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'data_directory_mode'
  properties: {
    value: '0700'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_data_sync_retry 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'data_sync_retry'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_DateStyle 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'DateStyle'
  properties: {
    value: 'ISO, MDY'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_deadlock_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'deadlock_timeout'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_assertions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_assertions'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_discard_caches 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_discard_caches'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_io_direct 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_io_direct'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_logical_replication_streaming 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_logical_replication_streaming'
  properties: {
    value: 'buffered'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_parallel_query 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_parallel_query'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_pretty_print 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_pretty_print'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_print_parse 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_print_parse'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_print_plan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_print_plan'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_debug_print_rewritten 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'debug_print_rewritten'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_statistics_target 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_statistics_target'
  properties: {
    value: '100'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_table_access_method 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_table_access_method'
  properties: {
    value: 'heap'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_tablespace 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_tablespace'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_text_search_config 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_text_search_config'
  properties: {
    value: 'pg_catalog.english'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_toast_compression 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_toast_compression'
  properties: {
    value: 'lz4'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_transaction_deferrable 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_transaction_deferrable'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_transaction_isolation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_transaction_isolation'
  properties: {
    value: 'read committed'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_default_transaction_read_only 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'default_transaction_read_only'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_duckdb_max_memory 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'duckdb.max_memory'
  properties: {
    value: '4096'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_duckdb_max_workers_per_postgres_scan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'duckdb.max_workers_per_postgres_scan'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_duckdb_memory_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'duckdb.memory_limit'
  properties: {
    value: '4096'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_duckdb_threads 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'duckdb.threads'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_duckdb_worker_threads 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'duckdb.worker_threads'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_dynamic_library_path 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'dynamic_library_path'
  properties: {
    value: '$libdir'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_dynamic_shared_memory_type 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'dynamic_shared_memory_type'
  properties: {
    value: 'posix'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_effective_cache_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'effective_cache_size'
  properties: {
    value: '114688'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_effective_io_concurrency 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'effective_io_concurrency'
  properties: {
    value: '16'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_async_append 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_async_append'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_bitmapscan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_bitmapscan'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_distinct_reordering 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_distinct_reordering'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_gathermerge 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_gathermerge'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_group_by_reordering 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_group_by_reordering'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_hashagg 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_hashagg'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_hashjoin 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_hashjoin'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_incremental_sort 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_incremental_sort'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_indexonlyscan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_indexonlyscan'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_indexscan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_indexscan'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_material 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_material'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_memoize 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_memoize'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_mergejoin 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_mergejoin'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_nestloop 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_nestloop'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_parallel_append 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_parallel_append'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_parallel_hash 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_parallel_hash'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_partition_pruning 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_partition_pruning'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_partitionwise_aggregate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_partitionwise_aggregate'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_partitionwise_join 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_partitionwise_join'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_presorted_aggregate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_presorted_aggregate'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_self_join_elimination 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_self_join_elimination'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_seqscan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_seqscan'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_sort 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_sort'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_enable_tidscan 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'enable_tidscan'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_escape_string_warning 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'escape_string_warning'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_event_source 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'event_source'
  properties: {
    value: 'PostgreSQL'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_event_triggers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'event_triggers'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_exit_on_error 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'exit_on_error'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_extension_control_path 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'extension_control_path'
  properties: {
    value: '$system'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_external_pid_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'external_pid_file'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_extra_float_digits 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'extra_float_digits'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_file_copy_method 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'file_copy_method'
  properties: {
    value: 'COPY'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_from_collapse_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'from_collapse_limit'
  properties: {
    value: '8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_fsync 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'fsync'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_full_page_writes 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'full_page_writes'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo_effort 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo_effort'
  properties: {
    value: '5'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo_generations 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo_generations'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo_pool_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo_pool_size'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo_seed 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo_seed'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo_selection_bias 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo_selection_bias'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_geqo_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'geqo_threshold'
  properties: {
    value: '12'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_gin_fuzzy_search_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'gin_fuzzy_search_limit'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_gin_pending_list_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'gin_pending_list_limit'
  properties: {
    value: '4096'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_gss_accept_delegation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'gss_accept_delegation'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_hash_mem_multiplier 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'hash_mem_multiplier'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_hba_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'hba_file'
  properties: {
    value: '/datadrive/pg/data/pg_hba.conf'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_hot_standby 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'hot_standby'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_hot_standby_feedback 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'hot_standby_feedback'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_huge_page_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'huge_page_size'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_huge_pages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'huge_pages'
  properties: {
    value: 'try'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_huge_pages_status 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'huge_pages_status'
  properties: {
    value: 'off'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_icu_validation_level 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'icu_validation_level'
  properties: {
    value: 'warning'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ident_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ident_file'
  properties: {
    value: '/datadrive/pg/data/pg_ident.conf'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_idle_in_transaction_session_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'idle_in_transaction_session_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_idle_replication_slot_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'idle_replication_slot_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_idle_session_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'idle_session_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ignore_checksum_failure 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ignore_checksum_failure'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ignore_invalid_pages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ignore_invalid_pages'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ignore_system_indexes 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ignore_system_indexes'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_in_hot_standby 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'in_hot_standby'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_integer_datetimes 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'integer_datetimes'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_IntervalStyle 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'IntervalStyle'
  properties: {
    value: 'postgres'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_io_combine_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'io_combine_limit'
  properties: {
    value: '16'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_io_max_combine_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'io_max_combine_limit'
  properties: {
    value: '16'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_io_max_concurrency 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'io_max_concurrency'
  properties: {
    value: '64'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_io_method 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'io_method'
  properties: {
    value: 'worker'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_io_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'io_workers'
  properties: {
    value: '3'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_above_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_above_cost'
  properties: {
    value: '100000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_debugging_support 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_debugging_support'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_dump_bitcode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_dump_bitcode'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_expressions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_expressions'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_inline_above_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_inline_above_cost'
  properties: {
    value: '500000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_optimize_above_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_optimize_above_cost'
  properties: {
    value: '500000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_profiling_support 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_profiling_support'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_provider 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_provider'
  properties: {
    value: 'llvmjit'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_jit_tuple_deforming 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'jit_tuple_deforming'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_join_collapse_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'join_collapse_limit'
  properties: {
    value: '8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_krb_caseins_users 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'krb_caseins_users'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_krb_server_keyfile 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'krb_server_keyfile'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_lc_messages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'lc_messages'
  properties: {
    value: 'en_US.utf8'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_lc_monetary 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'lc_monetary'
  properties: {
    value: 'en_US.utf-8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_lc_numeric 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'lc_numeric'
  properties: {
    value: 'en_US.utf-8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_lc_time 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'lc_time'
  properties: {
    value: 'en_US.utf8'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_listen_addresses 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'listen_addresses'
  properties: {
    value: '*'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_lo_compat_privileges 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'lo_compat_privileges'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_local_preload_libraries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'local_preload_libraries'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_lock_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'lock_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_autovacuum_min_duration 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_autovacuum_min_duration'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_checkpoints 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_checkpoints'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_connections'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_destination 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_destination'
  properties: {
    value: 'stderr'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_directory 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_directory'
  properties: {
    value: 'log'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_disconnections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_disconnections'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_duration 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_duration'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_error_verbosity 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_error_verbosity'
  properties: {
    value: 'default'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_executor_stats 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_executor_stats'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_file_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_file_mode'
  properties: {
    value: '0600'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_filename 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_filename'
  properties: {
    value: 'postgresql-%Y-%m-%d_%H%M%S.log'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_hostname 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_hostname'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_line_prefix 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_line_prefix'
  properties: {
    value: '%t-%c-'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_lock_failures 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_lock_failures'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_lock_waits 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_lock_waits'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_min_duration_sample 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_min_duration_sample'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_min_duration_statement 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_min_duration_statement'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_min_error_statement 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_min_error_statement'
  properties: {
    value: 'error'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_min_messages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_min_messages'
  properties: {
    value: 'warning'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_parameter_max_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_parameter_max_length'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_parameter_max_length_on_error 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_parameter_max_length_on_error'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_parser_stats 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_parser_stats'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_planner_stats 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_planner_stats'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_recovery_conflict_waits 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_recovery_conflict_waits'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_replication_commands 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_replication_commands'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_rotation_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_rotation_age'
  properties: {
    value: '60'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_rotation_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_rotation_size'
  properties: {
    value: '102400'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_startup_progress_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_startup_progress_interval'
  properties: {
    value: '10000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_statement 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_statement'
  properties: {
    value: 'none'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_statement_sample_rate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_statement_sample_rate'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_statement_stats 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_statement_stats'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_temp_files 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_temp_files'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_timezone 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_timezone'
  properties: {
    value: 'UTC'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_transaction_sample_rate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_transaction_sample_rate'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_log_truncate_on_rotation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'log_truncate_on_rotation'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_logfiles_download_enable 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'logfiles.download_enable'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_logfiles_retention_days 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'logfiles.retention_days'
  properties: {
    value: '3'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_logging_collector 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'logging_collector'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_logical_decoding_work_mem 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'logical_decoding_work_mem'
  properties: {
    value: '65536'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_maintenance_io_concurrency 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'maintenance_io_concurrency'
  properties: {
    value: '16'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_maintenance_work_mem 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'maintenance_work_mem'
  properties: {
    value: '40960'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_active_replication_origins 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_active_replication_origins'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_connections'
  properties: {
    value: '25'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_files_per_process 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_files_per_process'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_function_args 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_function_args'
  properties: {
    value: '100'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_identifier_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_identifier_length'
  properties: {
    value: '63'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_index_keys 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_index_keys'
  properties: {
    value: '32'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_locks_per_transaction 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_locks_per_transaction'
  properties: {
    value: '64'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_logical_replication_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_logical_replication_workers'
  properties: {
    value: '4'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_notify_queue_pages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_notify_queue_pages'
  properties: {
    value: '1048576'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_parallel_apply_workers_per_subscription 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_parallel_apply_workers_per_subscription'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_parallel_maintenance_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_parallel_maintenance_workers'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_parallel_workers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_parallel_workers'
  properties: {
    value: '8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_parallel_workers_per_gather 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_parallel_workers_per_gather'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_pred_locks_per_page 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_pred_locks_per_page'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_pred_locks_per_relation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_pred_locks_per_relation'
  properties: {
    value: '-2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_pred_locks_per_transaction 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_pred_locks_per_transaction'
  properties: {
    value: '64'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_prepared_transactions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_prepared_transactions'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_replication_slots 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_replication_slots'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_slot_wal_keep_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_slot_wal_keep_size'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_stack_depth 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_stack_depth'
  properties: {
    value: '2048'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_standby_archive_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_standby_archive_delay'
  properties: {
    value: '30000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_standby_streaming_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_standby_streaming_delay'
  properties: {
    value: '30000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_sync_workers_per_subscription 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_sync_workers_per_subscription'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_wal_senders 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_wal_senders'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_wal_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_wal_size'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_max_worker_processes 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'max_worker_processes'
  properties: {
    value: '8'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_md5_password_warnings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'md5_password_warnings'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_metrics_autovacuum_diagnostics 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'metrics.autovacuum_diagnostics'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_metrics_collector_database_activity 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'metrics.collector_database_activity'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_metrics_pgbouncer_diagnostics 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'metrics.pgbouncer_diagnostics'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_metrics_system_diagnostics 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'metrics.system_diagnostics'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_min_dynamic_shared_memory 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'min_dynamic_shared_memory'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_min_parallel_index_scan_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'min_parallel_index_scan_size'
  properties: {
    value: '64'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_min_parallel_table_scan_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'min_parallel_table_scan_size'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_min_wal_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'min_wal_size'
  properties: {
    value: '80'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_multixact_member_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'multixact_member_buffers'
  properties: {
    value: '32'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_multixact_offset_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'multixact_offset_buffers'
  properties: {
    value: '16'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_notify_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'notify_buffers'
  properties: {
    value: '16'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_num_os_semaphores 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'num_os_semaphores'
  properties: {
    value: '99'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_oauth_validator_libraries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'oauth_validator_libraries'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_parallel_leader_participation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'parallel_leader_participation'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_parallel_setup_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'parallel_setup_cost'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_parallel_tuple_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'parallel_tuple_cost'
  properties: {
    value: '0.1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_password_encryption 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'password_encryption'
  properties: {
    value: 'scram-sha-256'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_database 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.database'
  properties: {
    value: 'postgres'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_enable_superuser_instances 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.enable_superuser_instances'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_execution_acquire_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.execution_acquire_timeout'
  properties: {
    value: '30'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_host 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.host'
  properties: {
    value: '/tmp'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_list_instances_max_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.list_instances_max_limit'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_max_duroxide_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.max_duroxide_connections'
  properties: {
    value: '10'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_max_management_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.max_management_connections'
  properties: {
    value: '6'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_max_user_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.max_user_connections'
  properties: {
    value: '10'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_reconcile_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.reconcile_interval'
  properties: {
    value: '3600'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_retention_days 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.retention_days'
  properties: {
    value: '30'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_durable_worker_role 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_durable.worker_role'
  properties: {
    value: 'azuresu'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_hint_plan_debug_print 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_hint_plan.debug_print'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_hint_plan_enable_hint 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_hint_plan.enable_hint'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_hint_plan_enable_hint_table 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_hint_plan.enable_hint_table'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_hint_plan_message_level 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_hint_plan.message_level'
  properties: {
    value: 'log'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_hint_plan_parse_messages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_hint_plan.parse_messages'
  properties: {
    value: 'info'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_partman_bgw_analyze 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_partman_bgw.analyze'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_partman_bgw_dbname 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_partman_bgw.dbname'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_partman_bgw_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_partman_bgw.interval'
  properties: {
    value: '3600'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_partman_bgw_jobmon 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_partman_bgw.jobmon'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_partman_bgw_maintenance_wait 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_partman_bgw.maintenance_wait'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_partman_bgw_role 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_partman_bgw.role'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_prewarm_autoprewarm 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_prewarm.autoprewarm'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_prewarm_autoprewarm_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_prewarm.autoprewarm_interval'
  properties: {
    value: '300'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_emit_query_text 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.emit_query_text'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_interval_length_minutes 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.interval_length_minutes'
  properties: {
    value: '15'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_max_captured_queries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.max_captured_queries'
  properties: {
    value: '500'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_max_plan_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.max_plan_size'
  properties: {
    value: '7500'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_max_query_text_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.max_query_text_length'
  properties: {
    value: '6000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_parameters_capture_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.parameters_capture_mode'
  properties: {
    value: 'capture_parameterless_only'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_query_capture_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.query_capture_mode'
  properties: {
    value: 'none'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_retention_period_in_days 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.retention_period_in_days'
  properties: {
    value: '7'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_store_query_plans 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.store_query_plans'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_qs_track_utility 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_qs.track_utility'
  properties: {
    value: 'on'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_stat_statements_max 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_stat_statements.max'
  properties: {
    value: '5000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_stat_statements_save 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_stat_statements.save'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_stat_statements_track 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_stat_statements.track'
  properties: {
    value: 'none'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_stat_statements_track_planning 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_stat_statements.track_planning'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_stat_statements_track_utility 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_stat_statements.track_utility'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_textsearch_default_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_textsearch.default_limit'
  properties: {
    value: '1000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pg_textsearch_memtable_pages_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pg_textsearch.memtable_pages_threshold'
  properties: {
    value: '64'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaadauth_enable_group_sync 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaadauth.enable_group_sync'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaadauth_enable_logical_replication 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaadauth.enable_logical_replication'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log'
  properties: {
    value: 'none'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_catalog 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_catalog'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_client 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_client'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_level 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_level'
  properties: {
    value: 'log'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_parameter 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_parameter'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_parameter_max_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_parameter_max_size'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_relation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_relation'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_rows 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_rows'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_statement 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_statement'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_log_statement_once 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.log_statement_once'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgaudit_role 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgaudit.role'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_batch_inserts 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.batch_inserts'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_conflict_log_level 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.conflict_log_level'
  properties: {
    value: 'log'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_conflict_resolution 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.conflict_resolution'
  properties: {
    value: 'apply_remote'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_extra_connection_options 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.extra_connection_options'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_synchronous_commit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.synchronous_commit'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_temp_directory 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.temp_directory'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pglogical_use_spi 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pglogical.use_spi'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgms_stats_is_enabled_fs 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgms_stats.is_enabled_fs'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgms_wait_sampling_history_period 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgms_wait_sampling.history_period'
  properties: {
    value: '100'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pgms_wait_sampling_query_capture_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pgms_wait_sampling.query_capture_mode'
  properties: {
    value: 'none'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plan_cache_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plan_cache_mode'
  properties: {
    value: 'auto'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_compatibility_warnings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.compatibility_warnings'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_constants_tracing 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.constants_tracing'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_cursors_leaks 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.cursors_leaks'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_cursors_leaks_errlevel 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.cursors_leaks_errlevel'
  properties: {
    value: 'warning'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_enable_tracer 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.enable_tracer'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_fatal_errors 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.fatal_errors'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.mode'
  properties: {
    value: 'by_function'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_profiler 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.profiler'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_profiler_max_shared_chunks 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.profiler_max_shared_chunks'
  properties: {
    value: '15000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_regress_test_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.regress_test_mode'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_show_nonperformance_extra_warnings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.show_nonperformance_extra_warnings'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_show_nonperformance_warnings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.show_nonperformance_warnings'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_show_performance_warnings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.show_performance_warnings'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_strict_cursors_leaks 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.strict_cursors_leaks'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_trace_assert 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.trace_assert'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_trace_assert_verbosity 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.trace_assert_verbosity'
  properties: {
    value: 'default'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_tracer 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.tracer'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_tracer_errlevel 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.tracer_errlevel'
  properties: {
    value: 'notice'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_tracer_show_nsubxids 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.tracer_show_nsubxids'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_tracer_test_mode 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.tracer_test_mode'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_tracer_variable_max_length 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.tracer_variable_max_length'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_plpgsql_check_tracer_verbosity 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'plpgsql_check.tracer_verbosity'
  properties: {
    value: 'default'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_port 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'port'
  properties: {
    value: '5432'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_post_auth_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'post_auth_delay'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_postgis_gdal_enabled_drivers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'postgis.gdal_enabled_drivers'
  properties: {
    value: 'DISABLE_ALL'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_pre_auth_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'pre_auth_delay'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_primary_conninfo 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'primary_conninfo'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_primary_slot_name 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'primary_slot_name'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_quote_all_identifiers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'quote_all_identifiers'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_random_page_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'random_page_cost'
  properties: {
    value: '2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_agent_FP_bit_ratio 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.agent_FP_bit_ratio'
  properties: {
    value: '0.2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_avalon_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.avalon_fp_size'
  properties: {
    value: '512'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_dice_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.dice_threshold'
  properties: {
    value: '0.5'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_difference_FP_weight_agents 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.difference_FP_weight_agents'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_difference_FP_weight_nonagents 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.difference_FP_weight_nonagents'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_do_chiral_sss 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.do_chiral_sss'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_do_enhanced_stereo_sss 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.do_enhanced_stereo_sss'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_featmorgan_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.featmorgan_fp_size'
  properties: {
    value: '512'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_hashed_atompair_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.hashed_atompair_fp_size'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_hashed_torsion_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.hashed_torsion_fp_size'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_ignore_reaction_agents 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.ignore_reaction_agents'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_init_reaction 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.init_reaction'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_layered_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.layered_fp_size'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_morgan_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.morgan_fp_size'
  properties: {
    value: '512'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_move_unmmapped_reactants_to_agents 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.move_unmmapped_reactants_to_agents'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_rdkit_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.rdkit_fp_size'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_reaction_difference_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.reaction_difference_fp_size'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_reaction_difference_fp_type 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.reaction_difference_fp_type'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_reaction_sss_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.reaction_sss_fp_size'
  properties: {
    value: '4096'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_reaction_sss_fp_type 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.reaction_sss_fp_type'
  properties: {
    value: '5'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_sss_fp_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.sss_fp_size'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_tanimoto_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.tanimoto_threshold'
  properties: {
    value: '0.5'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_rdkit_threshold_unmapped_reactant_atoms 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'rdkit.threshold_unmapped_reactant_atoms'
  properties: {
    value: '0.2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_end_command 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_end_command'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_init_sync_method 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_init_sync_method'
  properties: {
    value: 'fsync'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_min_apply_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_min_apply_delay'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_prefetch 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_prefetch'
  properties: {
    value: 'try'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_action 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_action'
  properties: {
    value: 'pause'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_inclusive 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_inclusive'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_lsn 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_lsn'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_name 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_name'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_time 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_time'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_timeline 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_timeline'
  properties: {
    value: 'latest'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recovery_target_xid 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recovery_target_xid'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_recursive_worktable_factor 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'recursive_worktable_factor'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_remove_temp_files_after_crash 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'remove_temp_files_after_crash'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_require_secure_transport 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'require_secure_transport'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_reserved_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'reserved_connections'
  properties: {
    value: '5'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_restart_after_crash 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'restart_after_crash'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_restore_command 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'restore_command'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_restrict_nonsystem_relation_kind 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'restrict_nonsystem_relation_kind'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_row_security 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'row_security'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_scram_iterations 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'scram_iterations'
  properties: {
    value: '4096'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_search_path 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'search_path'
  properties: {
    value: '"$user", public'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_segment_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'segment_size'
  properties: {
    value: '131072'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_send_abort_for_crash 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'send_abort_for_crash'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_send_abort_for_kill 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'send_abort_for_kill'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_seq_page_cost 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'seq_page_cost'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_serializable_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'serializable_buffers'
  properties: {
    value: '32'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_server_encoding 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'server_encoding'
  properties: {
    value: 'UTF8'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_server_version 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'server_version'
  properties: {
    value: '18.6'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_server_version_num 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'server_version_num'
  properties: {
    value: '180006'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_session_preload_libraries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'session_preload_libraries'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_session_replication_role 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'session_replication_role'
  properties: {
    value: 'origin'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_shared_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'shared_buffers'
  properties: {
    value: '16384'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_shared_memory_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'shared_memory_size'
  properties: {
    value: '193'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_shared_memory_size_in_huge_pages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'shared_memory_size_in_huge_pages'
  properties: {
    value: '97'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_shared_memory_type 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'shared_memory_type'
  properties: {
    value: 'mmap'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_shared_preload_libraries 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'shared_preload_libraries'
  properties: {
    value: 'pg_cron,pg_stat_statements'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_squeeze_max_xlock_time 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'squeeze.max_xlock_time'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_squeeze_worker_autostart 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'squeeze.worker_autostart'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_squeeze_worker_role 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'squeeze.worker_role'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_squeeze_workers_per_database 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'squeeze.workers_per_database'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl'
  properties: {
    value: 'on'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_ca_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_ca_file'
  properties: {
    value: '/datadrive/certs/ca.pem'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_cert_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_cert_file'
  properties: {
    value: '/datadrive/certs/cert.pem'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_ciphers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_ciphers'
  properties: {
    value: 'ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305:ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_crl_dir 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_crl_dir'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_crl_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_crl_file'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_dh_params_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_dh_params_file'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_groups 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_groups'
  properties: {
    value: 'X25519:prime256v1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_key_file 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_key_file'
  properties: {
    value: '/datadrive/certs/key.pem'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_library 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_library'
  properties: {
    value: 'OpenSSL'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_max_protocol_version 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_max_protocol_version'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_min_protocol_version 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_min_protocol_version'
  properties: {
    value: 'TLSv1.2'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_passphrase_command 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_passphrase_command'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_passphrase_command_supports_reload 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_passphrase_command_supports_reload'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_prefer_server_ciphers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_prefer_server_ciphers'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_ssl_tls13_ciphers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'ssl_tls13_ciphers'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_standard_conforming_strings 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'standard_conforming_strings'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_statement_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'statement_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_stats_fetch_consistency 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'stats_fetch_consistency'
  properties: {
    value: 'cache'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_subtransaction_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'subtransaction_buffers'
  properties: {
    value: '32'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_summarize_wal 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'summarize_wal'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_superuser_reserved_connections 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'superuser_reserved_connections'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_sync_replication_slots 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'sync_replication_slots'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_synchronize_seqscans 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'synchronize_seqscans'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_synchronized_standby_slots 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'synchronized_standby_slots'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_synchronous_commit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'synchronous_commit'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_synchronous_standby_names 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'synchronous_standby_names'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_syslog_facility 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'syslog_facility'
  properties: {
    value: 'local0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_syslog_ident 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'syslog_ident'
  properties: {
    value: 'postgres'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_syslog_sequence_numbers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'syslog_sequence_numbers'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_syslog_split_messages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'syslog_split_messages'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_tcp_keepalives_count 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'tcp_keepalives_count'
  properties: {
    value: '9'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_tcp_keepalives_idle 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'tcp_keepalives_idle'
  properties: {
    value: '120'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_tcp_keepalives_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'tcp_keepalives_interval'
  properties: {
    value: '30'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_tcp_user_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'tcp_user_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_temp_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'temp_buffers'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_temp_file_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'temp_file_limit'
  properties: {
    value: '-1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_temp_tablespaces 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'temp_tablespaces'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_TimeZone 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'TimeZone'
  properties: {
    value: 'UTC'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_timezone_abbreviations 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'timezone_abbreviations'
  properties: {
    value: 'Default'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_trace_connection_negotiation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'trace_connection_negotiation'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_trace_notify 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'trace_notify'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_trace_sort 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'trace_sort'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_activities 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_activities'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_activity_query_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_activity_query_size'
  properties: {
    value: '1024'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_commit_timestamp 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_commit_timestamp'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_cost_delay_timing 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_cost_delay_timing'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_counts 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_counts'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_functions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_functions'
  properties: {
    value: 'none'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_io_timing 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_io_timing'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_track_wal_io_timing 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'track_wal_io_timing'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_transaction_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'transaction_buffers'
  properties: {
    value: '32'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_transaction_deferrable 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'transaction_deferrable'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_transaction_isolation 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'transaction_isolation'
  properties: {
    value: 'read committed'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_transaction_read_only 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'transaction_read_only'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_transaction_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'transaction_timeout'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_transform_null_equals 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'transform_null_equals'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_unix_socket_directories 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'unix_socket_directories'
  properties: {
    value: '/tmp,/tmp/tuning_sockets'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_unix_socket_group 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'unix_socket_group'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_unix_socket_permissions 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'unix_socket_permissions'
  properties: {
    value: '0777'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_update_process_title 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'update_process_title'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_buffer_usage_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_buffer_usage_limit'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_cost_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_cost_delay'
  properties: {
    value: '0'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_cost_limit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_cost_limit'
  properties: {
    value: '200'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_cost_page_dirty 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_cost_page_dirty'
  properties: {
    value: '20'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_cost_page_hit 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_cost_page_hit'
  properties: {
    value: '1'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_cost_page_miss 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_cost_page_miss'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_failsafe_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_failsafe_age'
  properties: {
    value: '1600000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_freeze_min_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_freeze_min_age'
  properties: {
    value: '50000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_freeze_table_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_freeze_table_age'
  properties: {
    value: '150000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_max_eager_freeze_failure_rate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_max_eager_freeze_failure_rate'
  properties: {
    value: '0.03'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_multixact_failsafe_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_multixact_failsafe_age'
  properties: {
    value: '1600000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_multixact_freeze_min_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_multixact_freeze_min_age'
  properties: {
    value: '5000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_multixact_freeze_table_age 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_multixact_freeze_table_age'
  properties: {
    value: '150000000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_vacuum_truncate 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'vacuum_truncate'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_block_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_block_size'
  properties: {
    value: '8192'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_buffers 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_buffers'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_compression 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_compression'
  properties: {
    value: 'zstd'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_consistency_checking 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_consistency_checking'
  properties: {
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_decode_buffer_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_decode_buffer_size'
  properties: {
    value: '524288'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_init_zero 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_init_zero'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_keep_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_keep_size'
  properties: {
    value: '400'
    source: 'user-override'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_level 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_level'
  properties: {
    value: 'replica'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_log_hints 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_log_hints'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_receiver_create_temp_slot 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_receiver_create_temp_slot'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_receiver_status_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_receiver_status_interval'
  properties: {
    value: '10'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_receiver_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_receiver_timeout'
  properties: {
    value: '60000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_recycle 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_recycle'
  properties: {
    value: 'on'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_retrieve_retry_interval 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_retrieve_retry_interval'
  properties: {
    value: '5000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_segment_size 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_segment_size'
  properties: {
    value: '16777216'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_sender_timeout 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_sender_timeout'
  properties: {
    value: '60000'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_skip_threshold 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_skip_threshold'
  properties: {
    value: '2048'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_summary_keep_time 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_summary_keep_time'
  properties: {
    value: '14400'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_sync_method 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_sync_method'
  properties: {
    value: 'fdatasync'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_writer_delay 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_writer_delay'
  properties: {
    value: '200'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_wal_writer_flush_after 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'wal_writer_flush_after'
  properties: {
    value: '128'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_work_mem 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'work_mem'
  properties: {
    value: '4096'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_xmlbinary 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'xmlbinary'
  properties: {
    value: 'base64'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_xmloption 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'xmloption'
  properties: {
    value: 'content'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_zero_damaged_pages 'Microsoft.DBforPostgreSQL/flexibleServers/configurations@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'zero_damaged_pages'
  properties: {
    value: 'off'
    source: 'system-default'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_maintenance 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_maintenance'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_azure_sys 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'azure_sys'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_postgres 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'postgres'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource flexibleServers_psql_sdl_prod_019_name_servicedesk 'Microsoft.DBforPostgreSQL/flexibleServers/databases@2026-04-01-preview' = {
  parent: flexibleServers_psql_sdl_prod_019_name_resource
  name: 'servicedesk'
  properties: {
    charset: 'UTF8'
    collation: 'en_US.utf8'
  }
}

resource components_appi_sdl_prod_01_name_resource 'microsoft.insights/components@2020-02-02' = {
  name: components_appi_sdl_prod_01_name
  location: 'westus3'
  kind: 'web'
  properties: {
    Application_Type: 'web'
    Flow_Type: 'Redfield'
    Request_Source: 'IbizaAIExtension'
    RetentionInDays: 90
    WorkspaceResourceId: workspaces_law_sdl_prod_01_name_resource.id
    IngestionMode: 'LogAnalytics'
    publicNetworkAccessForIngestion: 'Enabled'
    publicNetworkAccessForQuery: 'Enabled'
  }
}

resource components_appi_sdl_prod_01_name_degradationindependencyduration 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'degradationindependencyduration'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'degradationindependencyduration'
      DisplayName: 'Degradation in dependency duration'
      Description: 'Smart Detection rules notify you of performance anomaly issues.'
      HelpUrl: 'https://docs.microsoft.com/en-us/azure/application-insights/app-insights-proactive-performance-diagnostics'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: false
      SupportsEmailNotifications: true
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_degradationinserverresponsetime 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'degradationinserverresponsetime'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'degradationinserverresponsetime'
      DisplayName: 'Degradation in server response time'
      Description: 'Smart Detection rules notify you of performance anomaly issues.'
      HelpUrl: 'https://docs.microsoft.com/en-us/azure/application-insights/app-insights-proactive-performance-diagnostics'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: false
      SupportsEmailNotifications: true
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_digestMailConfiguration 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'digestMailConfiguration'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'digestMailConfiguration'
      DisplayName: 'Digest Mail Configuration'
      Description: 'This rule describes the digest mail preferences'
      HelpUrl: 'www.homail.com'
      IsHidden: true
      IsEnabledByDefault: true
      IsInPreview: false
      SupportsEmailNotifications: true
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_extension_billingdatavolumedailyspikeextension 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'extension_billingdatavolumedailyspikeextension'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'extension_billingdatavolumedailyspikeextension'
      DisplayName: 'Abnormal rise in daily data volume (preview)'
      Description: 'This detection rule automatically analyzes the billing data generated by your application, and can warn you about an unusual increase in your application\'s billing costs'
      HelpUrl: 'https://github.com/Microsoft/ApplicationInsights-Home/tree/master/SmartDetection/billing-data-volume-daily-spike.md'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_extension_canaryextension 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'extension_canaryextension'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'extension_canaryextension'
      DisplayName: 'Canary extension'
      Description: 'Canary extension'
      HelpUrl: 'https://github.com/Microsoft/ApplicationInsights-Home/blob/master/SmartDetection/'
      IsHidden: true
      IsEnabledByDefault: true
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_extension_exceptionchangeextension 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'extension_exceptionchangeextension'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'extension_exceptionchangeextension'
      DisplayName: 'Abnormal rise in exception volume (preview)'
      Description: 'This detection rule automatically analyzes the exceptions thrown in your application, and can warn you about unusual patterns in your exception telemetry.'
      HelpUrl: 'https://github.com/Microsoft/ApplicationInsights-Home/blob/master/SmartDetection/abnormal-rise-in-exception-volume.md'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_extension_memoryleakextension 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'extension_memoryleakextension'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'extension_memoryleakextension'
      DisplayName: 'Potential memory leak detected (preview)'
      Description: 'This detection rule automatically analyzes the memory consumption of each process in your application, and can warn you about potential memory leaks or increased memory consumption.'
      HelpUrl: 'https://github.com/Microsoft/ApplicationInsights-Home/tree/master/SmartDetection/memory-leak.md'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_extension_securityextensionspackage 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'extension_securityextensionspackage'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'extension_securityextensionspackage'
      DisplayName: 'Potential security issue detected (preview)'
      Description: 'This detection rule automatically analyzes the telemetry generated by your application and detects potential security issues.'
      HelpUrl: 'https://github.com/Microsoft/ApplicationInsights-Home/blob/master/SmartDetection/application-security-detection-pack.md'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_extension_traceseveritydetector 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'extension_traceseveritydetector'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'extension_traceseveritydetector'
      DisplayName: 'Degradation in trace severity ratio (preview)'
      Description: 'This detection rule automatically analyzes the trace logs emitted from your application, and can warn you about unusual patterns in the severity of your trace telemetry.'
      HelpUrl: 'https://github.com/Microsoft/ApplicationInsights-Home/blob/master/SmartDetection/degradation-in-trace-severity-ratio.md'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_longdependencyduration 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'longdependencyduration'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'longdependencyduration'
      DisplayName: 'Long dependency duration'
      Description: 'Smart Detection rules notify you of performance anomaly issues.'
      HelpUrl: 'https://docs.microsoft.com/en-us/azure/application-insights/app-insights-proactive-performance-diagnostics'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: false
      SupportsEmailNotifications: true
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_migrationToAlertRulesCompleted 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'migrationToAlertRulesCompleted'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'migrationToAlertRulesCompleted'
      DisplayName: 'Migration To Alert Rules Completed'
      Description: 'A configuration that controls the migration state of Smart Detection to Smart Alerts'
      HelpUrl: 'https://docs.microsoft.com/en-us/azure/application-insights/app-insights-proactive-performance-diagnostics'
      IsHidden: true
      IsEnabledByDefault: false
      IsInPreview: true
      SupportsEmailNotifications: false
    }
    enabled: false
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_slowpageloadtime 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'slowpageloadtime'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'slowpageloadtime'
      DisplayName: 'Slow page load time'
      Description: 'Smart Detection rules notify you of performance anomaly issues.'
      HelpUrl: 'https://docs.microsoft.com/en-us/azure/application-insights/app-insights-proactive-performance-diagnostics'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: false
      SupportsEmailNotifications: true
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource components_appi_sdl_prod_01_name_slowserverresponsetime 'microsoft.insights/components/ProactiveDetectionConfigs@2018-05-01-preview' = {
  parent: components_appi_sdl_prod_01_name_resource
  name: 'slowserverresponsetime'
  location: 'westus3'
  properties: {
    ruleDefinitions: {
      Name: 'slowserverresponsetime'
      DisplayName: 'Slow server response time'
      Description: 'Smart Detection rules notify you of performance anomaly issues.'
      HelpUrl: 'https://docs.microsoft.com/en-us/azure/application-insights/app-insights-proactive-performance-diagnostics'
      IsHidden: false
      IsEnabledByDefault: true
      IsInPreview: false
      SupportsEmailNotifications: true
    }
    enabled: true
    sendEmailsToSubscriptionOwners: true
    customEmails: []
  }
}

resource vaults_kv_sdl_prod_01_name_database_url 'Microsoft.KeyVault/vaults/secrets@2026-03-01-preview' = {
  parent: vaults_kv_sdl_prod_01_name_resource
  name: 'database-url'
  location: 'westus3'
  properties: {
    attributes: {
      enabled: true
    }
  }
}

resource vaults_kv_sdl_prod_01_name_ldap_bind_password 'Microsoft.KeyVault/vaults/secrets@2026-03-01-preview' = {
  parent: vaults_kv_sdl_prod_01_name_resource
  name: 'ldap-bind-password'
  location: 'westus3'
  properties: {
    attributes: {
      enabled: true
    }
  }
}

resource vaults_kv_sdl_prod_01_name_ldap_ca_cert 'Microsoft.KeyVault/vaults/secrets@2026-03-01-preview' = {
  parent: vaults_kv_sdl_prod_01_name_resource
  name: 'ldap-ca-cert'
  location: 'westus3'
  properties: {
    contentType: 'application/x-pem-file'
    attributes: {
      enabled: true
    }
  }
}

resource vaults_kv_sdl_prod_01_name_session_secret 'Microsoft.KeyVault/vaults/secrets@2026-03-01-preview' = {
  parent: vaults_kv_sdl_prod_01_name_resource
  name: 'session-secret'
  location: 'westus3'
  properties: {
    attributes: {
      enabled: true
    }
  }
}

resource vaults_kv_sdl_prod_01_name_session_secret_internal 'Microsoft.KeyVault/vaults/secrets@2026-03-01-preview' = {
  parent: vaults_kv_sdl_prod_01_name_resource
  name: 'session-secret-internal'
  location: 'westus3'
  properties: {
    attributes: {
      enabled: true
    }
  }
}

resource networkSecurityGroups_test_vm_01_nsg_name_ICMP_ALLOW 'Microsoft.Network/networkSecurityGroups/securityRules@2025-09-01' = {
  name: '${networkSecurityGroups_test_vm_01_nsg_name}/ICMP_ALLOW'
  properties: {
    sourcePortRange: '*'
    destinationPortRange: '*'
    sourceAddressPrefix: '10.1.1.0/24'
    destinationAddressPrefix: '*'
    priority: 310
    protocol: 'ICMP'
    access: 'Allow'
    direction: 'Inbound'
    sourcePortRanges: []
    destinationPortRanges: []
    sourceAddressPrefixes: []
    destinationAddressPrefixes: []
  }
  dependsOn: [
    networkSecurityGroups_test_vm_01_nsg_name_resource
  ]
}

resource networkSecurityGroups_test_vm_01_nsg_name_ICMP_ALLOW_OUT 'Microsoft.Network/networkSecurityGroups/securityRules@2025-09-01' = {
  name: '${networkSecurityGroups_test_vm_01_nsg_name}/ICMP_ALLOW_OUT'
  properties: {
    sourcePortRange: '*'
    destinationPortRange: '*'
    sourceAddressPrefix: '*'
    destinationAddressPrefix: '10.1.1.0/24'
    priority: 320
    protocol: 'ICMP'
    access: 'Allow'
    direction: 'Outbound'
    sourcePortRanges: []
    destinationPortRanges: []
    sourceAddressPrefixes: []
    destinationAddressPrefixes: []
  }
  dependsOn: [
    networkSecurityGroups_test_vm_01_nsg_name_resource
  ]
}

resource networkSecurityGroups_test_vm_01_nsg_name_RDP 'Microsoft.Network/networkSecurityGroups/securityRules@2025-09-01' = {
  name: '${networkSecurityGroups_test_vm_01_nsg_name}/RDP'
  properties: {
    sourcePortRange: '*'
    destinationPortRange: '3389'
    sourceAddressPrefix: '*'
    destinationAddressPrefix: '*'
    priority: 300
    protocol: 'Tcp'
    access: 'Allow'
    direction: 'Inbound'
    sourcePortRanges: []
    destinationPortRanges: []
    sourceAddressPrefixes: []
    destinationAddressPrefixes: []
  }
  dependsOn: [
    networkSecurityGroups_test_vm_01_nsg_name_resource
  ]
}

resource privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_a5996dd23832 'Microsoft.Network/privateDnsZones/A@2024-06-01' = {
  parent: privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_resource
  name: 'a5996dd23832'
  properties: {
    ttl: 30
    aRecords: [
      {
        ipv4Address: '10.10.2.4'
      }
    ]
  }
}

resource privateDnsZones_privatelink_azurewebsites_net_name_app_sdl_internal_01_hsgddcc2fmh9hjeh_scm_westus3_01 'Microsoft.Network/privateDnsZones/A@2024-06-01' = {
  parent: privateDnsZones_privatelink_azurewebsites_net_name_resource
  name: 'app-sdl-internal-01-hsgddcc2fmh9hjeh.scm.westus3-01'
  properties: {
    metadata: {
      creator: 'created by private endpoint pe-sdl-internal-01 with resource guid 66db8cb7-01c1-43ee-8d83-8e289ed97321'
    }
    ttl: 10
    aRecords: [
      {
        ipv4Address: '10.10.1.5'
      }
    ]
  }
}

resource privateDnsZones_privatelink_azurewebsites_net_name_app_sdl_internal_01_hsgddcc2fmh9hjeh_westus3_01 'Microsoft.Network/privateDnsZones/A@2024-06-01' = {
  parent: privateDnsZones_privatelink_azurewebsites_net_name_resource
  name: 'app-sdl-internal-01-hsgddcc2fmh9hjeh.westus3-01'
  properties: {
    metadata: {
      creator: 'created by private endpoint pe-sdl-internal-01 with resource guid 66db8cb7-01c1-43ee-8d83-8e289ed97321'
    }
    ttl: 10
    aRecords: [
      {
        ipv4Address: '10.10.1.5'
      }
    ]
  }
}

resource privateDnsZones_cryptiq_internal_name_dc01 'Microsoft.Network/privateDnsZones/A@2024-06-01' = {
  parent: privateDnsZones_cryptiq_internal_name_resource
  name: 'dc01'
  properties: {
    ttl: 3600
    aRecords: [
      {
        ipv4Address: '10.1.1.10'
      }
    ]
  }
}

resource Microsoft_Network_privateDnsZones_SOA_privateDnsZones_cryptiq_internal_name 'Microsoft.Network/privateDnsZones/SOA@2024-06-01' = {
  parent: privateDnsZones_cryptiq_internal_name_resource
  name: '@'
  properties: {
    ttl: 3600
    soaRecord: {
      email: 'azureprivatedns-host.microsoft.com'
      expireTime: 2419200
      host: 'azureprivatedns.net'
      minimumTtl: 10
      refreshTime: 3600
      retryTime: 300
      serialNumber: 1
    }
  }
}

resource Microsoft_Network_privateDnsZones_SOA_privateDnsZones_privatelink_azurewebsites_net_name 'Microsoft.Network/privateDnsZones/SOA@2024-06-01' = {
  parent: privateDnsZones_privatelink_azurewebsites_net_name_resource
  name: '@'
  properties: {
    ttl: 3600
    soaRecord: {
      email: 'azureprivatedns-host.microsoft.com'
      expireTime: 2419200
      host: 'azureprivatedns.net'
      minimumTtl: 10
      refreshTime: 3600
      retryTime: 300
      serialNumber: 1
    }
  }
}

resource Microsoft_Network_privateDnsZones_SOA_privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name 'Microsoft.Network/privateDnsZones/SOA@2024-06-01' = {
  parent: privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_resource
  name: '@'
  properties: {
    ttl: 3600
    soaRecord: {
      email: 'azureprivatedns-host.microsoft.com'
      expireTime: 2419200
      host: 'azureprivatedns.net'
      minimumTtl: 10
      refreshTime: 3600
      retryTime: 300
      serialNumber: 1
    }
  }
}

resource virtualNetworks_vnet_sdl_prod_1_name_GatewaySubnet 'Microsoft.Network/virtualNetworks/subnets@2025-09-01' = {
  name: '${virtualNetworks_vnet_sdl_prod_1_name}/GatewaySubnet'
  properties: {
    addressPrefixes: [
      '10.10.0.0/27'
    ]
    delegations: []
    privateEndpointNetworkPolicies: 'Disabled'
    privateLinkServiceNetworkPolicies: 'Enabled'
  }
  dependsOn: [
    virtualNetworks_vnet_sdl_prod_1_name_resource
  ]
}

resource virtualNetworks_vnet_sdl_prod_1_name_snet_app 'Microsoft.Network/virtualNetworks/subnets@2025-09-01' = {
  name: '${virtualNetworks_vnet_sdl_prod_1_name}/snet-app'
  properties: {
    addressPrefixes: [
      '10.10.1.0/24'
    ]
    delegations: []
    privateEndpointNetworkPolicies: 'Disabled'
    privateLinkServiceNetworkPolicies: 'Enabled'
  }
  dependsOn: [
    virtualNetworks_vnet_sdl_prod_1_name_resource
  ]
}

resource virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc 'Microsoft.Network/virtualNetworks/subnets@2025-09-01' = {
  name: '${virtualNetworks_vnet_sdl_prod_1_name}/snet-appsvc'
  properties: {
    addressPrefixes: [
      '10.10.3.0/26'
    ]
    delegations: [
      {
        name: 'Microsoft.Web/serverFarms'
        id: '${virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id}/delegations/Microsoft.Web/serverFarms'
        properties: {
          serviceName: 'Microsoft.Web/serverFarms'
        }
        type: 'Microsoft.Network/virtualNetworks/subnets/delegations'
      }
    ]
    privateEndpointNetworkPolicies: 'Disabled'
    privateLinkServiceNetworkPolicies: 'Enabled'
  }
  dependsOn: [
    virtualNetworks_vnet_sdl_prod_1_name_resource
  ]
}

resource virtualNetworks_vnet_sdl_prod_1_name_snet_data 'Microsoft.Network/virtualNetworks/subnets@2025-09-01' = {
  name: '${virtualNetworks_vnet_sdl_prod_1_name}/snet-data'
  properties: {
    addressPrefixes: [
      '10.10.2.0/26'
    ]
    serviceEndpoints: [
      {
        service: 'Microsoft.Storage'
        locations: [
          'westus3'
          'eastus'
        ]
      }
    ]
    delegations: [
      {
        name: 'dlg-Microsoft.DBforPostgreSQL-flexibleServers'
        id: '${virtualNetworks_vnet_sdl_prod_1_name_snet_data.id}/delegations/dlg-Microsoft.DBforPostgreSQL-flexibleServers'
        properties: {
          serviceName: 'Microsoft.DBforPostgreSQL/flexibleServers'
        }
        type: 'Microsoft.Network/virtualNetworks/subnets/delegations'
      }
    ]
    privateEndpointNetworkPolicies: 'Disabled'
    privateLinkServiceNetworkPolicies: 'Enabled'
  }
  dependsOn: [
    virtualNetworks_vnet_sdl_prod_1_name_resource
  ]
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_General_AlphabeticallySortedComputers 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_General|AlphabeticallySortedComputers'
  properties: {
    category: 'General Exploration'
    displayName: 'All Computers with their most recent data'
    version: 2
    query: 'search not(ObjectName == "Advisor Metrics" or ObjectName == "ManagedSpace") | summarize AggregatedValue = max(TimeGenerated) by Computer | limit 500000 | sort by Computer asc\r\n// Oql: NOT(ObjectName="Advisor Metrics" OR ObjectName=ManagedSpace) | measure max(TimeGenerated) by Computer | top 500000 | Sort Computer // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_General_dataPointsPerManagementGroup 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_General|dataPointsPerManagementGroup'
  properties: {
    category: 'General Exploration'
    displayName: 'Which Management Group is generating the most data points?'
    version: 2
    query: 'search * | summarize AggregatedValue = count() by ManagementGroupName\r\n// Oql: * | Measure count() by ManagementGroupName // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_General_dataTypeDistribution 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_General|dataTypeDistribution'
  properties: {
    category: 'General Exploration'
    displayName: 'Distribution of data Types'
    version: 2
    query: 'search * | extend Type = $table | summarize AggregatedValue = count() by Type\r\n// Oql: * | Measure count() by Type // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_General_StaleComputers 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_General|StaleComputers'
  properties: {
    category: 'General Exploration'
    displayName: 'Stale Computers (data older than 24 hours)'
    version: 2
    query: 'search not(ObjectName == "Advisor Metrics" or ObjectName == "ManagedSpace") | summarize lastdata = max(TimeGenerated) by Computer | limit 500000 | where lastdata < ago(24h)\r\n// Oql: NOT(ObjectName="Advisor Metrics" OR ObjectName=ManagedSpace) | measure max(TimeGenerated) as lastdata by Computer | top 500000 | where lastdata < NOW-24HOURS // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AllEvents 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AllEvents'
  properties: {
    category: 'Log Management'
    displayName: 'All Events'
    version: 2
    query: 'Event | sort by TimeGenerated desc\r\n// Oql: Type=Event // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AllSyslog 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AllSyslog'
  properties: {
    category: 'Log Management'
    displayName: 'All Syslogs'
    version: 2
    query: 'Syslog | sort by TimeGenerated desc\r\n// Oql: Type=Syslog // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AllSyslogByFacility 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AllSyslogByFacility'
  properties: {
    category: 'Log Management'
    displayName: 'All Syslog Records grouped by Facility'
    version: 2
    query: 'Syslog | summarize AggregatedValue = count() by Facility\r\n// Oql: Type=Syslog | Measure count() by Facility // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AllSyslogByProcess 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AllSyslogByProcessName'
  properties: {
    category: 'Log Management'
    displayName: 'All Syslog Records grouped by ProcessName'
    version: 2
    query: 'Syslog | summarize AggregatedValue = count() by ProcessName\r\n// Oql: Type=Syslog | Measure count() by ProcessName // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AllSyslogsWithErrors 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AllSyslogsWithErrors'
  properties: {
    category: 'Log Management'
    displayName: 'All Syslog Records with Errors'
    version: 2
    query: 'Syslog | where SeverityLevel == "error" | sort by TimeGenerated desc\r\n// Oql: Type=Syslog SeverityLevel=error // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AverageHTTPRequestTimeByClientIPAddress 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AverageHTTPRequestTimeByClientIPAddress'
  properties: {
    category: 'Log Management'
    displayName: 'Average HTTP Request time by Client IP Address'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = avg(TimeTaken) by cIP\r\n// Oql: Type=W3CIISLog | Measure Avg(TimeTaken) by cIP // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_AverageHTTPRequestTimeHTTPMethod 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|AverageHTTPRequestTimeHTTPMethod'
  properties: {
    category: 'Log Management'
    displayName: 'Average HTTP Request time by HTTP Method'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = avg(TimeTaken) by csMethod\r\n// Oql: Type=W3CIISLog | Measure Avg(TimeTaken) by csMethod // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountIISLogEntriesClientIPAddress 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountIISLogEntriesClientIPAddress'
  properties: {
    category: 'Log Management'
    displayName: 'Count of IIS Log Entries by Client IP Address'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by cIP\r\n// Oql: Type=W3CIISLog | Measure count() by cIP // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountIISLogEntriesHTTPRequestMethod 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountIISLogEntriesHTTPRequestMethod'
  properties: {
    category: 'Log Management'
    displayName: 'Count of IIS Log Entries by HTTP Request Method'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by csMethod\r\n// Oql: Type=W3CIISLog | Measure count() by csMethod // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountIISLogEntriesHTTPUserAgent 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountIISLogEntriesHTTPUserAgent'
  properties: {
    category: 'Log Management'
    displayName: 'Count of IIS Log Entries by HTTP User Agent'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by csUserAgent\r\n// Oql: Type=W3CIISLog | Measure count() by csUserAgent // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountOfIISLogEntriesByHostRequestedByClient 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountOfIISLogEntriesByHostRequestedByClient'
  properties: {
    category: 'Log Management'
    displayName: 'Count of IIS Log Entries by Host requested by client'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by csHost\r\n// Oql: Type=W3CIISLog | Measure count() by csHost // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountOfIISLogEntriesByURLForHost 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountOfIISLogEntriesByURLForHost'
  properties: {
    category: 'Log Management'
    displayName: 'Count of IIS Log Entries by URL for the host "www.contoso.com" (replace with your own)'
    version: 2
    query: 'search csHost == "www.contoso.com" | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by csUriStem\r\n// Oql: Type=W3CIISLog csHost="www.contoso.com" | Measure count() by csUriStem // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountOfIISLogEntriesByURLRequestedByClient 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountOfIISLogEntriesByURLRequestedByClient'
  properties: {
    category: 'Log Management'
    displayName: 'Count of IIS Log Entries by URL requested by client (without query strings)'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by csUriStem\r\n// Oql: Type=W3CIISLog | Measure count() by csUriStem // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_CountOfWarningEvents 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|CountOfWarningEvents'
  properties: {
    category: 'Log Management'
    displayName: 'Count of Events with level "Warning" grouped by Event ID'
    version: 2
    query: 'Event | where EventLevelName == "warning" | summarize AggregatedValue = count() by EventID\r\n// Oql: Type=Event EventLevelName=warning | Measure count() by EventID // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_DisplayBreakdownRespondCodes 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|DisplayBreakdownRespondCodes'
  properties: {
    category: 'Log Management'
    displayName: 'Shows breakdown of response codes'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by scStatus\r\n// Oql: Type=W3CIISLog | Measure count() by scStatus // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_EventsByEventLog 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|EventsByEventLog'
  properties: {
    category: 'Log Management'
    displayName: 'Count of Events grouped by Event Log'
    version: 2
    query: 'Event | summarize AggregatedValue = count() by EventLog\r\n// Oql: Type=Event | Measure count() by EventLog // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_EventsByEventsID 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|EventsByEventsID'
  properties: {
    category: 'Log Management'
    displayName: 'Count of Events grouped by Event ID'
    version: 2
    query: 'Event | summarize AggregatedValue = count() by EventID\r\n// Oql: Type=Event | Measure count() by EventID // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_EventsByEventSource 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|EventsByEventSource'
  properties: {
    category: 'Log Management'
    displayName: 'Count of Events grouped by Event Source'
    version: 2
    query: 'Event | summarize AggregatedValue = count() by Source\r\n// Oql: Type=Event | Measure count() by Source // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_EventsInOMBetween2000to3000 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|EventsInOMBetween2000to3000'
  properties: {
    category: 'Log Management'
    displayName: 'Events in the Operations Manager Event Log whose Event ID is in the range between 2000 and 3000'
    version: 2
    query: 'Event | where EventLog == "Operations Manager" and EventID >= 2000 and EventID <= 3000 | sort by TimeGenerated desc\r\n// Oql: Type=Event EventLog="Operations Manager" EventID:[2000..3000] // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_EventsWithStartedinEventID 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|EventsWithStartedinEventID'
  properties: {
    category: 'Log Management'
    displayName: 'Count of Events containing the word "started" grouped by EventID'
    version: 2
    query: 'search in (Event) "started" | summarize AggregatedValue = count() by EventID\r\n// Oql: Type=Event "started" | Measure count() by EventID // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_FindMaximumTimeTakenForEachPage 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|FindMaximumTimeTakenForEachPage'
  properties: {
    category: 'Log Management'
    displayName: 'Find the maximum time taken for each page'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = max(TimeTaken) by csUriStem\r\n// Oql: Type=W3CIISLog | Measure Max(TimeTaken) by csUriStem // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_IISLogEntriesForClientIP 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|IISLogEntriesForClientIP'
  properties: {
    category: 'Log Management'
    displayName: 'IIS Log Entries for a specific client IP Address (replace with your own)'
    version: 2
    query: 'search cIP == "192.168.0.1" | extend Type = $table | where Type == W3CIISLog | sort by TimeGenerated desc | project csUriStem, scBytes, csBytes, TimeTaken, scStatus\r\n// Oql: Type=W3CIISLog cIP="192.168.0.1" | Select csUriStem,scBytes,csBytes,TimeTaken,scStatus // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_ListAllIISLogEntries 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|ListAllIISLogEntries'
  properties: {
    category: 'Log Management'
    displayName: 'All IIS Log Entries'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | sort by TimeGenerated desc\r\n// Oql: Type=W3CIISLog // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_NoOfConnectionsToOMSDKService 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|NoOfConnectionsToOMSDKService'
  properties: {
    category: 'Log Management'
    displayName: 'How many connections to Operations Manager\'s SDK service by day'
    version: 2
    query: 'Event | where EventID == 26328 and EventLog == "Operations Manager" | summarize AggregatedValue = count() by bin(TimeGenerated, 1d) | sort by TimeGenerated desc\r\n// Oql: Type=Event EventID=26328 EventLog="Operations Manager" | Measure count() interval 1DAY // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_ServerRestartTime 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|ServerRestartTime'
  properties: {
    category: 'Log Management'
    displayName: 'When did my servers initiate restart?'
    version: 2
    query: 'search in (Event) "shutdown" and EventLog == "System" and Source == "User32" and EventID == 1074 | sort by TimeGenerated desc | project TimeGenerated, Computer\r\n// Oql: shutdown Type=Event EventLog=System Source=User32 EventID=1074 | Select TimeGenerated,Computer // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_Show404PagesList 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|Show404PagesList'
  properties: {
    category: 'Log Management'
    displayName: 'Shows which pages people are getting a 404 for'
    version: 2
    query: 'search scStatus == 404 | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by csUriStem\r\n// Oql: Type=W3CIISLog scStatus=404 | Measure count() by csUriStem // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_ShowServersThrowingInternalServerError 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|ShowServersThrowingInternalServerError'
  properties: {
    category: 'Log Management'
    displayName: 'Shows servers that are throwing internal server error'
    version: 2
    query: 'search scStatus == 500 | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = count() by sComputerName\r\n// Oql: Type=W3CIISLog scStatus=500 | Measure count() by sComputerName // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_TotalBytesReceivedByEachAzureRoleInstance 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|TotalBytesReceivedByEachAzureRoleInstance'
  properties: {
    category: 'Log Management'
    displayName: 'Total Bytes received by each Azure Role Instance'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = sum(csBytes) by RoleInstance\r\n// Oql: Type=W3CIISLog | Measure Sum(csBytes) by RoleInstance // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_TotalBytesReceivedByEachIISComputer 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|TotalBytesReceivedByEachIISComputer'
  properties: {
    category: 'Log Management'
    displayName: 'Total Bytes received by each IIS Computer'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = sum(csBytes) by Computer | limit 500000\r\n// Oql: Type=W3CIISLog | Measure Sum(csBytes) by Computer | top 500000 // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_TotalBytesRespondedToClientsByClientIPAddress 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|TotalBytesRespondedToClientsByClientIPAddress'
  properties: {
    category: 'Log Management'
    displayName: 'Total Bytes responded back to clients by Client IP Address'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = sum(scBytes) by cIP\r\n// Oql: Type=W3CIISLog | Measure Sum(scBytes) by cIP // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_TotalBytesRespondedToClientsByEachIISServerIPAddress 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|TotalBytesRespondedToClientsByEachIISServerIPAddress'
  properties: {
    category: 'Log Management'
    displayName: 'Total Bytes responded back to clients by each IIS ServerIP Address'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = sum(scBytes) by sIP\r\n// Oql: Type=W3CIISLog | Measure Sum(scBytes) by sIP // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_TotalBytesSentByClientIPAddress 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|TotalBytesSentByClientIPAddress'
  properties: {
    category: 'Log Management'
    displayName: 'Total Bytes sent by Client IP Address'
    version: 2
    query: 'search * | extend Type = $table | where Type == W3CIISLog | summarize AggregatedValue = sum(csBytes) by cIP\r\n// Oql: Type=W3CIISLog | Measure Sum(csBytes) by cIP // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PEF: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_WarningEvents 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|WarningEvents'
  properties: {
    category: 'Log Management'
    displayName: 'All Events with level "Warning"'
    version: 2
    query: 'Event | where EventLevelName == "warning" | sort by TimeGenerated desc\r\n// Oql: Type=Event EventLevelName=warning // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_WindowsFireawallPolicySettingsChanged 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|WindowsFireawallPolicySettingsChanged'
  properties: {
    category: 'Log Management'
    displayName: 'Windows Firewall Policy settings have changed'
    version: 2
    query: 'Event | where EventLog == "Microsoft-Windows-Windows Firewall With Advanced Security/Firewall" and EventID == 2008 | sort by TimeGenerated desc\r\n// Oql: Type=Event EventLog="Microsoft-Windows-Windows Firewall With Advanced Security/Firewall" EventID=2008 // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_LogManagement_workspaces_law_sdl_prod_01_name_LogManagement_WindowsFireawallPolicySettingsChangedByMachines 'Microsoft.OperationalInsights/workspaces/savedSearches@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogManagement(${workspaces_law_sdl_prod_01_name})_LogManagement|WindowsFireawallPolicySettingsChangedByMachines'
  properties: {
    category: 'Log Management'
    displayName: 'On which machines and how many times have Windows Firewall Policy settings changed'
    version: 2
    query: 'Event | where EventLog == "Microsoft-Windows-Windows Firewall With Advanced Security/Firewall" and EventID == 2008 | summarize AggregatedValue = count() by Computer | limit 500000\r\n// Oql: Type=Event EventLog="Microsoft-Windows-Windows Firewall With Advanced Security/Firewall" EventID=2008 | measure count() by Computer | top 500000 // Args: {OQ: True; WorkspaceId: 00000000-0000-0000-0000-000000000000} // Settings: {PTT: True; SortI: True; SortF: True} // Version: 0.1.122'
  }
}

resource workspaces_law_sdl_prod_01_name_AACAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AACAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AACAudit'
      displayName: 'AACAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AACHttpRequest 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AACHttpRequest'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AACHttpRequest'
      displayName: 'AACHttpRequest'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADAgentRiskEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADAgentRiskEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADAgentRiskEvents'
      displayName: 'AADAgentRiskEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADB2CRequestLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADB2CRequestLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADB2CRequestLogs'
      displayName: 'AADB2CRequestLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADCustomSecurityAttributeAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADCustomSecurityAttributeAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADCustomSecurityAttributeAuditLogs'
      displayName: 'AADCustomSecurityAttributeAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesAccountLogon 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesAccountLogon'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesAccountLogon'
      displayName: 'AADDomainServicesAccountLogon'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesAccountManagement 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesAccountManagement'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesAccountManagement'
      displayName: 'AADDomainServicesAccountManagement'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesDirectoryServiceAccess 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesDirectoryServiceAccess'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesDirectoryServiceAccess'
      displayName: 'AADDomainServicesDirectoryServiceAccess'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesDNSAuditsDynamicUpdates 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesDNSAuditsDynamicUpdates'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesDNSAuditsDynamicUpdates'
      displayName: 'AADDomainServicesDNSAuditsDynamicUpdates'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesDNSAuditsGeneral 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesDNSAuditsGeneral'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesDNSAuditsGeneral'
      displayName: 'AADDomainServicesDNSAuditsGeneral'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesLogonLogoff 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesLogonLogoff'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesLogonLogoff'
      displayName: 'AADDomainServicesLogonLogoff'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesPolicyChange 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesPolicyChange'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesPolicyChange'
      displayName: 'AADDomainServicesPolicyChange'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesPrivilegeUse 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesPrivilegeUse'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesPrivilegeUse'
      displayName: 'AADDomainServicesPrivilegeUse'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADDomainServicesSystemSecurity 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADDomainServicesSystemSecurity'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADDomainServicesSystemSecurity'
      displayName: 'AADDomainServicesSystemSecurity'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADFirstPartyToFirstPartySignInLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADFirstPartyToFirstPartySignInLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADFirstPartyToFirstPartySignInLogs'
      displayName: 'AADFirstPartyToFirstPartySignInLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADGraphActivityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADGraphActivityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADGraphActivityLogs'
      displayName: 'AADGraphActivityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADManagedIdentitySignInLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADManagedIdentitySignInLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADManagedIdentitySignInLogs'
      displayName: 'AADManagedIdentitySignInLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADNonInteractiveUserSignInLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADNonInteractiveUserSignInLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADNonInteractiveUserSignInLogs'
      displayName: 'AADNonInteractiveUserSignInLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADProvisioningLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADProvisioningLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADProvisioningLogs'
      displayName: 'AADProvisioningLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADRiskyAgents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADRiskyAgents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADRiskyAgents'
      displayName: 'AADRiskyAgents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADRiskyServicePrincipals 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADRiskyServicePrincipals'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADRiskyServicePrincipals'
      displayName: 'AADRiskyServicePrincipals'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADRiskyUsers 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADRiskyUsers'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADRiskyUsers'
      displayName: 'AADRiskyUsers'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADServicePrincipalRiskEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADServicePrincipalRiskEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADServicePrincipalRiskEvents'
      displayName: 'AADServicePrincipalRiskEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADServicePrincipalSignInLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADServicePrincipalSignInLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADServicePrincipalSignInLogs'
      displayName: 'AADServicePrincipalSignInLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AADUserRiskEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AADUserRiskEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AADUserRiskEvents'
      displayName: 'AADUserRiskEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ABSBotRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ABSBotRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ABSBotRequests'
      displayName: 'ABSBotRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACICollaborationAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACICollaborationAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACICollaborationAudit'
      displayName: 'ACICollaborationAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACLTransactionLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACLTransactionLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACLTransactionLogs'
      displayName: 'ACLTransactionLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACLUserDefinedLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACLUserDefinedLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACLUserDefinedLogs'
      displayName: 'ACLUserDefinedLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACRConnectedClientList 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACRConnectedClientList'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACRConnectedClientList'
      displayName: 'ACRConnectedClientList'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACREntraAuthenticationAuditLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACREntraAuthenticationAuditLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACREntraAuthenticationAuditLog'
      displayName: 'ACREntraAuthenticationAuditLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSAdvancedMessagingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSAdvancedMessagingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSAdvancedMessagingOperations'
      displayName: 'ACSAdvancedMessagingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSAuthIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSAuthIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSAuthIncomingOperations'
      displayName: 'ACSAuthIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSBillingUsage 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSBillingUsage'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSBillingUsage'
      displayName: 'ACSBillingUsage'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallAutomationIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallAutomationIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallAutomationIncomingOperations'
      displayName: 'ACSCallAutomationIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallAutomationMediaSummary 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallAutomationMediaSummary'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallAutomationMediaSummary'
      displayName: 'ACSCallAutomationMediaSummary'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallAutomationStreamingUsage 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallAutomationStreamingUsage'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallAutomationStreamingUsage'
      displayName: 'ACSCallAutomationStreamingUsage'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallClientMediaStatsTimeSeries 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallClientMediaStatsTimeSeries'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallClientMediaStatsTimeSeries'
      displayName: 'ACSCallClientMediaStatsTimeSeries'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallClientOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallClientOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallClientOperations'
      displayName: 'ACSCallClientOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallClientServiceRequestAndOutcome 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallClientServiceRequestAndOutcome'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallClientServiceRequestAndOutcome'
      displayName: 'ACSCallClientServiceRequestAndOutcome'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallClosedCaptionsSummary 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallClosedCaptionsSummary'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallClosedCaptionsSummary'
      displayName: 'ACSCallClosedCaptionsSummary'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallDiagnostics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallDiagnostics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallDiagnostics'
      displayName: 'ACSCallDiagnostics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallDiagnosticsUpdates 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallDiagnosticsUpdates'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallDiagnosticsUpdates'
      displayName: 'ACSCallDiagnosticsUpdates'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallingMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallingMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallingMetrics'
      displayName: 'ACSCallingMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallRecordingIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallRecordingIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallRecordingIncomingOperations'
      displayName: 'ACSCallRecordingIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallRecordingSummary 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallRecordingSummary'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallRecordingSummary'
      displayName: 'ACSCallRecordingSummary'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallSummary 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallSummary'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallSummary'
      displayName: 'ACSCallSummary'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallSummaryUpdates 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallSummaryUpdates'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallSummaryUpdates'
      displayName: 'ACSCallSummaryUpdates'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSCallSurvey 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSCallSurvey'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSCallSurvey'
      displayName: 'ACSCallSurvey'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSChatIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSChatIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSChatIncomingOperations'
      displayName: 'ACSChatIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSEmailSendMailOperational 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSEmailSendMailOperational'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSEmailSendMailOperational'
      displayName: 'ACSEmailSendMailOperational'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSEmailStatusUpdateOperational 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSEmailStatusUpdateOperational'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSEmailStatusUpdateOperational'
      displayName: 'ACSEmailStatusUpdateOperational'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSEmailUserEngagementOperational 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSEmailUserEngagementOperational'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSEmailUserEngagementOperational'
      displayName: 'ACSEmailUserEngagementOperational'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSJobRouterIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSJobRouterIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSJobRouterIncomingOperations'
      displayName: 'ACSJobRouterIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSOptOutManagementOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSOptOutManagementOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSOptOutManagementOperations'
      displayName: 'ACSOptOutManagementOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSRoomsIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSRoomsIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSRoomsIncomingOperations'
      displayName: 'ACSRoomsIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ACSSMSIncomingOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ACSSMSIncomingOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ACSSMSIncomingOperations'
      displayName: 'ACSSMSIncomingOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADAssessmentRecommendation'
      displayName: 'ADAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AddonAzureBackupAlerts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AddonAzureBackupAlerts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AddonAzureBackupAlerts'
      displayName: 'AddonAzureBackupAlerts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AddonAzureBackupJobs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AddonAzureBackupJobs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AddonAzureBackupJobs'
      displayName: 'AddonAzureBackupJobs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AddonAzureBackupPolicy 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AddonAzureBackupPolicy'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AddonAzureBackupPolicy'
      displayName: 'AddonAzureBackupPolicy'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AddonAzureBackupProtectedInstance 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AddonAzureBackupProtectedInstance'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AddonAzureBackupProtectedInstance'
      displayName: 'AddonAzureBackupProtectedInstance'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AddonAzureBackupStorage 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AddonAzureBackupStorage'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AddonAzureBackupStorage'
      displayName: 'AddonAzureBackupStorage'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFActivityRun 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFActivityRun'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFActivityRun'
      displayName: 'ADFActivityRun'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFAirflowSchedulerLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFAirflowSchedulerLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFAirflowSchedulerLogs'
      displayName: 'ADFAirflowSchedulerLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFAirflowTaskLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFAirflowTaskLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFAirflowTaskLogs'
      displayName: 'ADFAirflowTaskLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFAirflowWebLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFAirflowWebLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFAirflowWebLogs'
      displayName: 'ADFAirflowWebLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFAirflowWorkerLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFAirflowWorkerLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFAirflowWorkerLogs'
      displayName: 'ADFAirflowWorkerLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFPipelineRun 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFPipelineRun'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFPipelineRun'
      displayName: 'ADFPipelineRun'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSandboxActivityRun 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSandboxActivityRun'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSandboxActivityRun'
      displayName: 'ADFSandboxActivityRun'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSandboxPipelineRun 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSandboxPipelineRun'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSandboxPipelineRun'
      displayName: 'ADFSandboxPipelineRun'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSignInLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSignInLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSignInLogs'
      displayName: 'ADFSSignInLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSISIntegrationRuntimeLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSISIntegrationRuntimeLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSISIntegrationRuntimeLogs'
      displayName: 'ADFSSISIntegrationRuntimeLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSISPackageEventMessageContext 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSISPackageEventMessageContext'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSISPackageEventMessageContext'
      displayName: 'ADFSSISPackageEventMessageContext'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSISPackageEventMessages 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSISPackageEventMessages'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSISPackageEventMessages'
      displayName: 'ADFSSISPackageEventMessages'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSISPackageExecutableStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSISPackageExecutableStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSISPackageExecutableStatistics'
      displayName: 'ADFSSISPackageExecutableStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSISPackageExecutionComponentPhases 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSISPackageExecutionComponentPhases'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSISPackageExecutionComponentPhases'
      displayName: 'ADFSSISPackageExecutionComponentPhases'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFSSISPackageExecutionDataStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFSSISPackageExecutionDataStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFSSISPackageExecutionDataStatistics'
      displayName: 'ADFSSISPackageExecutionDataStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADFTriggerRun 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADFTriggerRun'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADFTriggerRun'
      displayName: 'ADFTriggerRun'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADGSyslogEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADGSyslogEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADGSyslogEvent'
      displayName: 'ADGSyslogEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADReplicationResult 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADReplicationResult'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADReplicationResult'
      displayName: 'ADReplicationResult'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADSecurityAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADSecurityAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADSecurityAssessmentRecommendation'
      displayName: 'ADSecurityAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADTDataHistoryOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADTDataHistoryOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADTDataHistoryOperation'
      displayName: 'ADTDataHistoryOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADTDigitalTwinsOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADTDigitalTwinsOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADTDigitalTwinsOperation'
      displayName: 'ADTDigitalTwinsOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADTEventRoutesOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADTEventRoutesOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADTEventRoutesOperation'
      displayName: 'ADTEventRoutesOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADTModelsOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADTModelsOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADTModelsOperation'
      displayName: 'ADTModelsOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADTQueryOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADTQueryOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADTQueryOperation'
      displayName: 'ADTQueryOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXCommand 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXCommand'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXCommand'
      displayName: 'ADXCommand'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXDataOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXDataOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXDataOperation'
      displayName: 'ADXDataOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXIngestionBatching 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXIngestionBatching'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXIngestionBatching'
      displayName: 'ADXIngestionBatching'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXJournal 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXJournal'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXJournal'
      displayName: 'ADXJournal'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXQuery 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXQuery'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXQuery'
      displayName: 'ADXQuery'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXTableDetails 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXTableDetails'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXTableDetails'
      displayName: 'ADXTableDetails'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ADXTableUsageStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ADXTableUsageStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ADXTableUsageStatistics'
      displayName: 'ADXTableUsageStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AegDataPlaneRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AegDataPlaneRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AegDataPlaneRequests'
      displayName: 'AegDataPlaneRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AegDeliveryFailureLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AegDeliveryFailureLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AegDeliveryFailureLogs'
      displayName: 'AegDeliveryFailureLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AegPublishFailureLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AegPublishFailureLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AegPublishFailureLogs'
      displayName: 'AegPublishFailureLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AEWAssignmentBlobLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AEWAssignmentBlobLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AEWAssignmentBlobLogs'
      displayName: 'AEWAssignmentBlobLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AEWAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AEWAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AEWAuditLogs'
      displayName: 'AEWAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AEWComputePipelinesLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AEWComputePipelinesLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AEWComputePipelinesLogs'
      displayName: 'AEWComputePipelinesLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AEWExperimentAssignmentSummary 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AEWExperimentAssignmentSummary'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AEWExperimentAssignmentSummary'
      displayName: 'AEWExperimentAssignmentSummary'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AEWExperimentScorecardMetricPairs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AEWExperimentScorecardMetricPairs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AEWExperimentScorecardMetricPairs'
      displayName: 'AEWExperimentScorecardMetricPairs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AEWExperimentScorecards 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AEWExperimentScorecards'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AEWExperimentScorecards'
      displayName: 'AEWExperimentScorecards'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AFSAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AFSAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AFSAuditLogs'
      displayName: 'AFSAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGCAccessLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGCAccessLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGCAccessLogs'
      displayName: 'AGCAccessLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGCFirewallLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGCFirewallLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGCFirewallLogs'
      displayName: 'AGCFirewallLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgentFabricFlowLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgentFabricFlowLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgentFabricFlowLogs'
      displayName: 'AgentFabricFlowLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodApplicationAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodApplicationAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodApplicationAuditLogs'
      displayName: 'AgriFoodApplicationAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodFarmManagementLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodFarmManagementLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodFarmManagementLogs'
      displayName: 'AgriFoodFarmManagementLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodFarmOperationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodFarmOperationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodFarmOperationLogs'
      displayName: 'AgriFoodFarmOperationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodInsightLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodInsightLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodInsightLogs'
      displayName: 'AgriFoodInsightLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodJobProcessedLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodJobProcessedLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodJobProcessedLogs'
      displayName: 'AgriFoodJobProcessedLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodModelInferenceLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodModelInferenceLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodModelInferenceLogs'
      displayName: 'AgriFoodModelInferenceLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodProviderAuthLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodProviderAuthLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodProviderAuthLogs'
      displayName: 'AgriFoodProviderAuthLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodSatelliteLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodSatelliteLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodSatelliteLogs'
      displayName: 'AgriFoodSatelliteLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodSensorManagementLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodSensorManagementLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodSensorManagementLogs'
      displayName: 'AgriFoodSensorManagementLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AgriFoodWeatherLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AgriFoodWeatherLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AgriFoodWeatherLogs'
      displayName: 'AgriFoodWeatherLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGSGrafanaAlertAuthFailure 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGSGrafanaAlertAuthFailure'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGSGrafanaAlertAuthFailure'
      displayName: 'AGSGrafanaAlertAuthFailure'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGSGrafanaLoginEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGSGrafanaLoginEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGSGrafanaLoginEvents'
      displayName: 'AGSGrafanaLoginEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGSGrafanaUsageInsightsEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGSGrafanaUsageInsightsEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGSGrafanaUsageInsightsEvents'
      displayName: 'AGSGrafanaUsageInsightsEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGSUpdateEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGSUpdateEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGSUpdateEvents'
      displayName: 'AGSUpdateEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGWAccessLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGWAccessLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGWAccessLogs'
      displayName: 'AGWAccessLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGWFirewallLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGWFirewallLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGWFirewallLogs'
      displayName: 'AGWFirewallLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AGWPerformanceLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AGWPerformanceLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AGWPerformanceLogs'
      displayName: 'AGWPerformanceLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AHCIDiagnosticLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AHCIDiagnosticLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AHCIDiagnosticLogs'
      displayName: 'AHCIDiagnosticLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AHDSDeidAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AHDSDeidAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AHDSDeidAuditLogs'
      displayName: 'AHDSDeidAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AHDSDicomAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AHDSDicomAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AHDSDicomAuditLogs'
      displayName: 'AHDSDicomAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AHDSDicomDiagnosticLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AHDSDicomDiagnosticLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AHDSDicomDiagnosticLogs'
      displayName: 'AHDSDicomDiagnosticLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AHDSMedTechDiagnosticLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AHDSMedTechDiagnosticLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AHDSMedTechDiagnosticLogs'
      displayName: 'AHDSMedTechDiagnosticLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AirflowDagProcessingLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AirflowDagProcessingLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AirflowDagProcessingLogs'
      displayName: 'AirflowDagProcessingLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AKSAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AKSAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AKSAudit'
      displayName: 'AKSAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AKSAuditAdmin 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AKSAuditAdmin'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AKSAuditAdmin'
      displayName: 'AKSAuditAdmin'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AKSControlPlane 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AKSControlPlane'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AKSControlPlane'
      displayName: 'AKSControlPlane'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ALBHealthEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ALBHealthEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ALBHealthEvent'
      displayName: 'ALBHealthEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Alert 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Alert'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Alert'
      displayName: 'Alert'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMAHealth 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMAHealth'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMAHealth'
      displayName: 'AMAHealth'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlComputeClusterEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlComputeClusterEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlComputeClusterEvent'
      displayName: 'AmlComputeClusterEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlComputeClusterNodeEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlComputeClusterNodeEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlComputeClusterNodeEvent'
      displayName: 'AmlComputeClusterNodeEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlComputeCpuGpuUtilization 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlComputeCpuGpuUtilization'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlComputeCpuGpuUtilization'
      displayName: 'AmlComputeCpuGpuUtilization'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlComputeInstanceEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlComputeInstanceEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlComputeInstanceEvent'
      displayName: 'AmlComputeInstanceEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlComputeJobEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlComputeJobEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlComputeJobEvent'
      displayName: 'AmlComputeJobEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlDataLabelEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlDataLabelEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlDataLabelEvent'
      displayName: 'AmlDataLabelEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlDataSetEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlDataSetEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlDataSetEvent'
      displayName: 'AmlDataSetEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlDataStoreEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlDataStoreEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlDataStoreEvent'
      displayName: 'AmlDataStoreEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlDeploymentEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlDeploymentEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlDeploymentEvent'
      displayName: 'AmlDeploymentEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlEnvironmentEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlEnvironmentEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlEnvironmentEvent'
      displayName: 'AmlEnvironmentEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlInferencingEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlInferencingEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlInferencingEvent'
      displayName: 'AmlInferencingEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMLManagedNetworkEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMLManagedNetworkEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMLManagedNetworkEvent'
      displayName: 'AMLManagedNetworkEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlModelsEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlModelsEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlModelsEvent'
      displayName: 'AmlModelsEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlOnlineEndpointConsoleLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlOnlineEndpointConsoleLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlOnlineEndpointConsoleLog'
      displayName: 'AmlOnlineEndpointConsoleLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlOnlineEndpointEventLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlOnlineEndpointEventLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlOnlineEndpointEventLog'
      displayName: 'AmlOnlineEndpointEventLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlOnlineEndpointTrafficLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlOnlineEndpointTrafficLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlOnlineEndpointTrafficLog'
      displayName: 'AmlOnlineEndpointTrafficLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlPipelineEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlPipelineEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlPipelineEvent'
      displayName: 'AmlPipelineEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlRegistryReadEventsLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlRegistryReadEventsLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlRegistryReadEventsLog'
      displayName: 'AmlRegistryReadEventsLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlRegistryWriteEventsLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlRegistryWriteEventsLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlRegistryWriteEventsLog'
      displayName: 'AmlRegistryWriteEventsLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlRunEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlRunEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlRunEvent'
      displayName: 'AmlRunEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AmlRunStatusChangedEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AmlRunStatusChangedEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AmlRunStatusChangedEvent'
      displayName: 'AmlRunStatusChangedEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMSKeyDeliveryRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMSKeyDeliveryRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMSKeyDeliveryRequests'
      displayName: 'AMSKeyDeliveryRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMSLiveEventOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMSLiveEventOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMSLiveEventOperations'
      displayName: 'AMSLiveEventOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMSMediaAccountHealth 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMSMediaAccountHealth'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMSMediaAccountHealth'
      displayName: 'AMSMediaAccountHealth'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMSStreamingEndpointRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMSStreamingEndpointRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMSStreamingEndpointRequests'
      displayName: 'AMSStreamingEndpointRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AMWMetricsUsageDetails 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AMWMetricsUsageDetails'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AMWMetricsUsageDetails'
      displayName: 'AMWMetricsUsageDetails'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ANFFileAccess 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ANFFileAccess'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ANFFileAccess'
      displayName: 'ANFFileAccess'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ANFTopClientReadIOPS 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ANFTopClientReadIOPS'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ANFTopClientReadIOPS'
      displayName: 'ANFTopClientReadIOPS'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ANFTopClientWriteIOPS 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ANFTopClientWriteIOPS'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ANFTopClientWriteIOPS'
      displayName: 'ANFTopClientWriteIOPS'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ANFTopFileReadIOPS 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ANFTopFileReadIOPS'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ANFTopFileReadIOPS'
      displayName: 'ANFTopFileReadIOPS'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ANFTopFileWriteIOPS 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ANFTopFileWriteIOPS'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ANFTopFileWriteIOPS'
      displayName: 'ANFTopFileWriteIOPS'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AOIDatabaseQuery 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AOIDatabaseQuery'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AOIDatabaseQuery'
      displayName: 'AOIDatabaseQuery'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AOIDigestion 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AOIDigestion'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AOIDigestion'
      displayName: 'AOIDigestion'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AOIStorage 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AOIStorage'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AOIStorage'
      displayName: 'AOIStorage'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ApiManagementGatewayLlmLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ApiManagementGatewayLlmLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ApiManagementGatewayLlmLog'
      displayName: 'ApiManagementGatewayLlmLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ApiManagementGatewayLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ApiManagementGatewayLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ApiManagementGatewayLogs'
      displayName: 'ApiManagementGatewayLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ApiManagementGatewayMCPLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ApiManagementGatewayMCPLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ApiManagementGatewayMCPLog'
      displayName: 'ApiManagementGatewayMCPLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ApiManagementWebSocketConnectionLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ApiManagementWebSocketConnectionLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ApiManagementWebSocketConnectionLogs'
      displayName: 'ApiManagementWebSocketConnectionLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_APIMDevPortalAuditDiagnosticLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'APIMDevPortalAuditDiagnosticLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'APIMDevPortalAuditDiagnosticLog'
      displayName: 'APIMDevPortalAuditDiagnosticLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppAvailabilityResults 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppAvailabilityResults'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppAvailabilityResults'
      displayName: 'AppAvailabilityResults'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppBrowserTimings 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppBrowserTimings'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppBrowserTimings'
      displayName: 'AppBrowserTimings'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppCenterError 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppCenterError'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppCenterError'
      displayName: 'AppCenterError'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppDependencies 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppDependencies'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppDependencies'
      displayName: 'AppDependencies'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppEnvSessionConsoleLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppEnvSessionConsoleLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppEnvSessionConsoleLogs'
      displayName: 'AppEnvSessionConsoleLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppEnvSessionLifecycleLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppEnvSessionLifecycleLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppEnvSessionLifecycleLogs'
      displayName: 'AppEnvSessionLifecycleLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppEnvSessionPoolEventLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppEnvSessionPoolEventLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppEnvSessionPoolEventLogs'
      displayName: 'AppEnvSessionPoolEventLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppEnvSpringAppConsoleLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppEnvSpringAppConsoleLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppEnvSpringAppConsoleLogs'
      displayName: 'AppEnvSpringAppConsoleLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppEvents'
      displayName: 'AppEvents'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppExceptions 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppExceptions'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppExceptions'
      displayName: 'AppExceptions'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppGenAIContent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppGenAIContent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppGenAIContent'
      displayName: 'AppGenAIContent'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppMetrics'
      displayName: 'AppMetrics'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppPageViews 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPageViews'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppPageViews'
      displayName: 'AppPageViews'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppPerformanceCounters 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPerformanceCounters'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppPerformanceCounters'
      displayName: 'AppPerformanceCounters'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppPlatformBuildLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPlatformBuildLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppPlatformBuildLogs'
      displayName: 'AppPlatformBuildLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppPlatformContainerEventLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPlatformContainerEventLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppPlatformContainerEventLogs'
      displayName: 'AppPlatformContainerEventLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppPlatformIngressLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPlatformIngressLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppPlatformIngressLogs'
      displayName: 'AppPlatformIngressLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppPlatformLogsforSpring 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPlatformLogsforSpring'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppPlatformLogsforSpring'
      displayName: 'AppPlatformLogsforSpring'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppPlatformSystemLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppPlatformSystemLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppPlatformSystemLogs'
      displayName: 'AppPlatformSystemLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppRequests'
      displayName: 'AppRequests'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceAntivirusScanAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceAntivirusScanAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceAntivirusScanAuditLogs'
      displayName: 'AppServiceAntivirusScanAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceAppLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceAppLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceAppLogs'
      displayName: 'AppServiceAppLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceAuditLogs'
      displayName: 'AppServiceAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceAuthenticationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceAuthenticationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceAuthenticationLogs'
      displayName: 'AppServiceAuthenticationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceConsoleLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceConsoleLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceConsoleLogs'
      displayName: 'AppServiceConsoleLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceEnvironmentPlatformLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceEnvironmentPlatformLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceEnvironmentPlatformLogs'
      displayName: 'AppServiceEnvironmentPlatformLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceFileAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceFileAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceFileAuditLogs'
      displayName: 'AppServiceFileAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceHTTPLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceHTTPLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceHTTPLogs'
      displayName: 'AppServiceHTTPLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceIPSecAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceIPSecAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceIPSecAuditLogs'
      displayName: 'AppServiceIPSecAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServicePlatformLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServicePlatformLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServicePlatformLogs'
      displayName: 'AppServicePlatformLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppServiceServerlessSecurityPluginData 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppServiceServerlessSecurityPluginData'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AppServiceServerlessSecurityPluginData'
      displayName: 'AppServiceServerlessSecurityPluginData'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AppSystemEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppSystemEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppSystemEvents'
      displayName: 'AppSystemEvents'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AppTraces 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AppTraces'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AppTraces'
      displayName: 'AppTraces'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_ArcK8sAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ArcK8sAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ArcK8sAudit'
      displayName: 'ArcK8sAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ArcK8sAuditAdmin 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ArcK8sAuditAdmin'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ArcK8sAuditAdmin'
      displayName: 'ArcK8sAuditAdmin'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ArcK8sControlPlane 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ArcK8sControlPlane'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ArcK8sControlPlane'
      displayName: 'ArcK8sControlPlane'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASCAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASCAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASCAuditLogs'
      displayName: 'ASCAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASCDeviceEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASCDeviceEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASCDeviceEvents'
      displayName: 'ASCDeviceEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRJobs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRJobs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRJobs'
      displayName: 'ASRJobs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRReplicatedItems 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRReplicatedItems'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRReplicatedItems'
      displayName: 'ASRReplicatedItems'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRv2HealthEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRv2HealthEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRv2HealthEvents'
      displayName: 'ASRv2HealthEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRv2JobEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRv2JobEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRv2JobEvents'
      displayName: 'ASRv2JobEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRv2ProtectedItems 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRv2ProtectedItems'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRv2ProtectedItems'
      displayName: 'ASRv2ProtectedItems'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRv2ReplicationExtensions 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRv2ReplicationExtensions'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRv2ReplicationExtensions'
      displayName: 'ASRv2ReplicationExtensions'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRv2ReplicationPolicies 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRv2ReplicationPolicies'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRv2ReplicationPolicies'
      displayName: 'ASRv2ReplicationPolicies'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ASRv2ReplicationVaults 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ASRv2ReplicationVaults'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ASRv2ReplicationVaults'
      displayName: 'ASRv2ReplicationVaults'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ATCExpressRouteCircuitIpfix 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ATCExpressRouteCircuitIpfix'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ATCExpressRouteCircuitIpfix'
      displayName: 'ATCExpressRouteCircuitIpfix'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ATCMicrosoftPeeringMetadata 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ATCMicrosoftPeeringMetadata'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ATCMicrosoftPeeringMetadata'
      displayName: 'ATCMicrosoftPeeringMetadata'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ATCPrivatePeeringMetadata 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ATCPrivatePeeringMetadata'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ATCPrivatePeeringMetadata'
      displayName: 'ATCPrivatePeeringMetadata'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AuditLogs'
      displayName: 'AuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AutoscaleEvaluationsLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AutoscaleEvaluationsLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AutoscaleEvaluationsLog'
      displayName: 'AutoscaleEvaluationsLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AutoscaleScaleActionsLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AutoscaleScaleActionsLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AutoscaleScaleActionsLog'
      displayName: 'AutoscaleScaleActionsLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVNMConnectivityConfigurationChange 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVNMConnectivityConfigurationChange'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVNMConnectivityConfigurationChange'
      displayName: 'AVNMConnectivityConfigurationChange'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVNMIPAMPoolAllocationChange 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVNMIPAMPoolAllocationChange'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVNMIPAMPoolAllocationChange'
      displayName: 'AVNMIPAMPoolAllocationChange'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVNMNetworkGroupMembershipChange 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVNMNetworkGroupMembershipChange'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVNMNetworkGroupMembershipChange'
      displayName: 'AVNMNetworkGroupMembershipChange'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVNMRuleCollectionChange 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVNMRuleCollectionChange'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVNMRuleCollectionChange'
      displayName: 'AVNMRuleCollectionChange'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVSEsxiFirewallSyslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVSEsxiFirewallSyslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVSEsxiFirewallSyslog'
      displayName: 'AVSEsxiFirewallSyslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVSEsxiSyslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVSEsxiSyslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVSEsxiSyslog'
      displayName: 'AVSEsxiSyslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVSNsxEdgeSyslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVSNsxEdgeSyslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVSNsxEdgeSyslog'
      displayName: 'AVSNsxEdgeSyslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVSNsxManagerSyslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVSNsxManagerSyslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVSNsxManagerSyslog'
      displayName: 'AVSNsxManagerSyslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVSSyslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVSSyslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVSSyslog'
      displayName: 'AVSSyslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AVSVcSyslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AVSVcSyslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AVSVcSyslog'
      displayName: 'AVSVcSyslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWApplicationRule 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWApplicationRule'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWApplicationRule'
      displayName: 'AZFWApplicationRule'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWApplicationRuleAggregation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWApplicationRuleAggregation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWApplicationRuleAggregation'
      displayName: 'AZFWApplicationRuleAggregation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWDnsFlowTrace 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWDnsFlowTrace'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWDnsFlowTrace'
      displayName: 'AZFWDnsFlowTrace'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWDnsQuery 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWDnsQuery'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWDnsQuery'
      displayName: 'AZFWDnsQuery'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWFatFlow 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWFatFlow'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWFatFlow'
      displayName: 'AZFWFatFlow'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWFlowTrace 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWFlowTrace'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWFlowTrace'
      displayName: 'AZFWFlowTrace'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWIdpsSignature 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWIdpsSignature'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWIdpsSignature'
      displayName: 'AZFWIdpsSignature'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWInternalFqdnResolutionFailure 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWInternalFqdnResolutionFailure'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWInternalFqdnResolutionFailure'
      displayName: 'AZFWInternalFqdnResolutionFailure'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWNatRule 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWNatRule'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWNatRule'
      displayName: 'AZFWNatRule'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWNatRuleAggregation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWNatRuleAggregation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWNatRuleAggregation'
      displayName: 'AZFWNatRuleAggregation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWNetworkRule 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWNetworkRule'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWNetworkRule'
      displayName: 'AZFWNetworkRule'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWNetworkRuleAggregation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWNetworkRuleAggregation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWNetworkRuleAggregation'
      displayName: 'AZFWNetworkRuleAggregation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZFWThreatIntel 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZFWThreatIntel'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZFWThreatIntel'
      displayName: 'AZFWThreatIntel'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZKVAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZKVAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZKVAuditLogs'
      displayName: 'AZKVAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZKVPolicyEvaluationDetailsLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZKVPolicyEvaluationDetailsLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZKVPolicyEvaluationDetailsLogs'
      displayName: 'AZKVPolicyEvaluationDetailsLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSApplicationMetricLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSApplicationMetricLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSApplicationMetricLogs'
      displayName: 'AZMSApplicationMetricLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSArchiveLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSArchiveLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSArchiveLogs'
      displayName: 'AZMSArchiveLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSAutoscaleLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSAutoscaleLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSAutoscaleLogs'
      displayName: 'AZMSAutoscaleLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSCustomerManagedKeyUserLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSCustomerManagedKeyUserLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSCustomerManagedKeyUserLogs'
      displayName: 'AZMSCustomerManagedKeyUserLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSDiagnosticErrorLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSDiagnosticErrorLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSDiagnosticErrorLogs'
      displayName: 'AZMSDiagnosticErrorLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSHybridConnectionsEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSHybridConnectionsEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSHybridConnectionsEvents'
      displayName: 'AZMSHybridConnectionsEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSKafkaCoordinatorLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSKafkaCoordinatorLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSKafkaCoordinatorLogs'
      displayName: 'AZMSKafkaCoordinatorLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSKafkaUserErrorLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSKafkaUserErrorLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSKafkaUserErrorLogs'
      displayName: 'AZMSKafkaUserErrorLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSOperationalLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSOperationalLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSOperationalLogs'
      displayName: 'AZMSOperationalLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSRunTimeAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSRunTimeAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSRunTimeAuditLogs'
      displayName: 'AZMSRunTimeAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AZMSVnetConnectionEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AZMSVnetConnectionEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AZMSVnetConnectionEvents'
      displayName: 'AZMSVnetConnectionEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureActivity 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureActivity'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'AzureActivity'
      displayName: 'AzureActivity'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_AzureActivityV2 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureActivityV2'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureActivityV2'
      displayName: 'AzureActivityV2'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureAssessmentRecommendation'
      displayName: 'AzureAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureAttestationDiagnostics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureAttestationDiagnostics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureAttestationDiagnostics'
      displayName: 'AzureAttestationDiagnostics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureBackupOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureBackupOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureBackupOperations'
      displayName: 'AzureBackupOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureDevOpsAuditing 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureDevOpsAuditing'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureDevOpsAuditing'
      displayName: 'AzureDevOpsAuditing'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureLoadTestingOperation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureLoadTestingOperation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureLoadTestingOperation'
      displayName: 'AzureLoadTestingOperation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureMetrics'
      displayName: 'AzureMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureMetricsV2 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureMetricsV2'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureMetricsV2'
      displayName: 'AzureMetricsV2'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureMonitorPipelineLogErrors 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureMonitorPipelineLogErrors'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureMonitorPipelineLogErrors'
      displayName: 'AzureMonitorPipelineLogErrors'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLAutomaticTuning 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLAutomaticTuning'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLAutomaticTuning'
      displayName: 'AzureSQLAutomaticTuning'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLBlocks 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLBlocks'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLBlocks'
      displayName: 'AzureSQLBlocks'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLDatabaseWaitStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLDatabaseWaitStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLDatabaseWaitStatistics'
      displayName: 'AzureSQLDatabaseWaitStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLDeadlocks 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLDeadlocks'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLDeadlocks'
      displayName: 'AzureSQLDeadlocks'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLErrors 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLErrors'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLErrors'
      displayName: 'AzureSQLErrors'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLQueryStoreRuntimeStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLQueryStoreRuntimeStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLQueryStoreRuntimeStatistics'
      displayName: 'AzureSQLQueryStoreRuntimeStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLQueryStoreWaitStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLQueryStoreWaitStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLQueryStoreWaitStatistics'
      displayName: 'AzureSQLQueryStoreWaitStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLResourceUsageStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLResourceUsageStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLResourceUsageStats'
      displayName: 'AzureSQLResourceUsageStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_AzureSQLTimeouts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'AzureSQLTimeouts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'AzureSQLTimeouts'
      displayName: 'AzureSQLTimeouts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_BehaviorEntities 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'BehaviorEntities'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'BehaviorEntities'
      displayName: 'BehaviorEntities'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_BehaviorInfo 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'BehaviorInfo'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'BehaviorInfo'
      displayName: 'BehaviorInfo'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_BlockchainApplicationLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'BlockchainApplicationLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'BlockchainApplicationLog'
      displayName: 'BlockchainApplicationLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_BlockchainProxyLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'BlockchainProxyLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'BlockchainProxyLog'
      displayName: 'BlockchainProxyLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CassandraAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CassandraAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CassandraAudit'
      displayName: 'CassandraAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CassandraLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CassandraLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CassandraLogs'
      displayName: 'CassandraLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CCFApplicationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CCFApplicationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CCFApplicationLogs'
      displayName: 'CCFApplicationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBCassandraRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBCassandraRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBCassandraRequests'
      displayName: 'CDBCassandraRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBControlPlaneRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBControlPlaneRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBControlPlaneRequests'
      displayName: 'CDBControlPlaneRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBDataPlaneRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBDataPlaneRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBDataPlaneRequests'
      displayName: 'CDBDataPlaneRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBDataPlaneRequests15M 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBDataPlaneRequests15M'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBDataPlaneRequests15M'
      displayName: 'CDBDataPlaneRequests15M'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBDataPlaneRequests5M 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBDataPlaneRequests5M'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBDataPlaneRequests5M'
      displayName: 'CDBDataPlaneRequests5M'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBGremlinRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBGremlinRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBGremlinRequests'
      displayName: 'CDBGremlinRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBMongoRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBMongoRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBMongoRequests'
      displayName: 'CDBMongoRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBPartitionKeyRUConsumption 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBPartitionKeyRUConsumption'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBPartitionKeyRUConsumption'
      displayName: 'CDBPartitionKeyRUConsumption'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBPartitionKeyStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBPartitionKeyStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBPartitionKeyStatistics'
      displayName: 'CDBPartitionKeyStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBQueryRuntimeStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBQueryRuntimeStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBQueryRuntimeStatistics'
      displayName: 'CDBQueryRuntimeStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CDBTableApiRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CDBTableApiRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CDBTableApiRequests'
      displayName: 'CDBTableApiRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ChaosStudioExperimentEventLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ChaosStudioExperimentEventLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ChaosStudioExperimentEventLogs'
      displayName: 'ChaosStudioExperimentEventLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CHSMServiceOperationAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CHSMServiceOperationAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CHSMServiceOperationAuditLogs'
      displayName: 'CHSMServiceOperationAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CIEventsAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CIEventsAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CIEventsAudit'
      displayName: 'CIEventsAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CIEventsOperational 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CIEventsOperational'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CIEventsOperational'
      displayName: 'CIEventsOperational'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CloudHsmHardwareOperationAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CloudHsmHardwareOperationAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CloudHsmHardwareOperationAuditLogs'
      displayName: 'CloudHsmHardwareOperationAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CloudHsmServiceOperationAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CloudHsmServiceOperationAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CloudHsmServiceOperationAuditLogs'
      displayName: 'CloudHsmServiceOperationAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ComputerGroup 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ComputerGroup'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ComputerGroup'
      displayName: 'ComputerGroup'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerAppConsoleLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerAppConsoleLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerAppConsoleLogs'
      displayName: 'ContainerAppConsoleLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerAppHTTPLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerAppHTTPLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerAppHTTPLogs'
      displayName: 'ContainerAppHTTPLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerAppSystemLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerAppSystemLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerAppSystemLogs'
      displayName: 'ContainerAppSystemLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerEvent'
      displayName: 'ContainerEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerImageInventory 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerImageInventory'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerImageInventory'
      displayName: 'ContainerImageInventory'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerInstanceLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerInstanceLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerInstanceLog'
      displayName: 'ContainerInstanceLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerInventory 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerInventory'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerInventory'
      displayName: 'ContainerInventory'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerLog'
      displayName: 'ContainerLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerLogV2 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerLogV2'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerLogV2'
      displayName: 'ContainerLogV2'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerNetworkLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerNetworkLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerNetworkLogs'
      displayName: 'ContainerNetworkLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerNodeInventory 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerNodeInventory'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerNodeInventory'
      displayName: 'ContainerNodeInventory'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerRegistryLoginEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerRegistryLoginEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerRegistryLoginEvents'
      displayName: 'ContainerRegistryLoginEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerRegistryRepositoryEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerRegistryRepositoryEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerRegistryRepositoryEvents'
      displayName: 'ContainerRegistryRepositoryEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ContainerServiceLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ContainerServiceLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ContainerServiceLog'
      displayName: 'ContainerServiceLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_CoreAzureBackup 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'CoreAzureBackup'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'CoreAzureBackup'
      displayName: 'CoreAzureBackup'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksAccounts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksAccounts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksAccounts'
      displayName: 'DatabricksAccounts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksApps 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksApps'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksApps'
      displayName: 'DatabricksApps'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksBrickStoreHttpGateway 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksBrickStoreHttpGateway'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksBrickStoreHttpGateway'
      displayName: 'DatabricksBrickStoreHttpGateway'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksBudgetPolicyCentral 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksBudgetPolicyCentral'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksBudgetPolicyCentral'
      displayName: 'DatabricksBudgetPolicyCentral'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksCapsule8Dataplane 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksCapsule8Dataplane'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksCapsule8Dataplane'
      displayName: 'DatabricksCapsule8Dataplane'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksClamAVScan 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksClamAVScan'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksClamAVScan'
      displayName: 'DatabricksClamAVScan'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksCloudStorageMetadata 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksCloudStorageMetadata'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksCloudStorageMetadata'
      displayName: 'DatabricksCloudStorageMetadata'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksClusterLibraries 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksClusterLibraries'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksClusterLibraries'
      displayName: 'DatabricksClusterLibraries'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksClusterPolicies 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksClusterPolicies'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksClusterPolicies'
      displayName: 'DatabricksClusterPolicies'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksClusters 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksClusters'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksClusters'
      displayName: 'DatabricksClusters'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksDashboards 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksDashboards'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksDashboards'
      displayName: 'DatabricksDashboards'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksDatabricksSQL 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksDatabricksSQL'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksDatabricksSQL'
      displayName: 'DatabricksDatabricksSQL'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksDataMonitoring 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksDataMonitoring'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksDataMonitoring'
      displayName: 'DatabricksDataMonitoring'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksDataRooms 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksDataRooms'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksDataRooms'
      displayName: 'DatabricksDataRooms'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksDBFS 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksDBFS'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksDBFS'
      displayName: 'DatabricksDBFS'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksDeltaPipelines 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksDeltaPipelines'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksDeltaPipelines'
      displayName: 'DatabricksDeltaPipelines'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksFeatureStore 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksFeatureStore'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksFeatureStore'
      displayName: 'DatabricksFeatureStore'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksFiles 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksFiles'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksFiles'
      displayName: 'DatabricksFiles'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksFilesystem 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksFilesystem'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksFilesystem'
      displayName: 'DatabricksFilesystem'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksGenie 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksGenie'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksGenie'
      displayName: 'DatabricksGenie'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksGitCredentials 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksGitCredentials'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksGitCredentials'
      displayName: 'DatabricksGitCredentials'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksGlobalInitScripts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksGlobalInitScripts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksGlobalInitScripts'
      displayName: 'DatabricksGlobalInitScripts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksGroups 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksGroups'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksGroups'
      displayName: 'DatabricksGroups'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksIAMRole 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksIAMRole'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksIAMRole'
      displayName: 'DatabricksIAMRole'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksIngestion 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksIngestion'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksIngestion'
      displayName: 'DatabricksIngestion'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksInstancePools 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksInstancePools'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksInstancePools'
      displayName: 'DatabricksInstancePools'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksJobs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksJobs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksJobs'
      displayName: 'DatabricksJobs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksLakeviewConfig 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksLakeviewConfig'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksLakeviewConfig'
      displayName: 'DatabricksLakeviewConfig'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksLineageTracking 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksLineageTracking'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksLineageTracking'
      displayName: 'DatabricksLineageTracking'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksMarketplaceConsumer 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksMarketplaceConsumer'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksMarketplaceConsumer'
      displayName: 'DatabricksMarketplaceConsumer'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksMarketplaceProvider 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksMarketplaceProvider'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksMarketplaceProvider'
      displayName: 'DatabricksMarketplaceProvider'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksMLflowAcledArtifact 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksMLflowAcledArtifact'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksMLflowAcledArtifact'
      displayName: 'DatabricksMLflowAcledArtifact'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksMLflowExperiment 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksMLflowExperiment'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksMLflowExperiment'
      displayName: 'DatabricksMLflowExperiment'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksModelRegistry 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksModelRegistry'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksModelRegistry'
      displayName: 'DatabricksModelRegistry'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksNotebook 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksNotebook'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksNotebook'
      displayName: 'DatabricksNotebook'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksOnlineTables 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksOnlineTables'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksOnlineTables'
      displayName: 'DatabricksOnlineTables'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksPartnerHub 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksPartnerHub'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksPartnerHub'
      displayName: 'DatabricksPartnerHub'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksPredictiveOptimization 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksPredictiveOptimization'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksPredictiveOptimization'
      displayName: 'DatabricksPredictiveOptimization'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksRBAC 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksRBAC'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksRBAC'
      displayName: 'DatabricksRBAC'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksRemoteHistoryService 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksRemoteHistoryService'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksRemoteHistoryService'
      displayName: 'DatabricksRemoteHistoryService'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksRepos 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksRepos'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksRepos'
      displayName: 'DatabricksRepos'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksRFA 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksRFA'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksRFA'
      displayName: 'DatabricksRFA'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksSecrets 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksSecrets'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksSecrets'
      displayName: 'DatabricksSecrets'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksServerlessRealTimeInference 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksServerlessRealTimeInference'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksServerlessRealTimeInference'
      displayName: 'DatabricksServerlessRealTimeInference'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksSQL 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksSQL'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksSQL'
      displayName: 'DatabricksSQL'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksSQLPermissions 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksSQLPermissions'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksSQLPermissions'
      displayName: 'DatabricksSQLPermissions'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksSSH 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksSSH'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksSSH'
      displayName: 'DatabricksSSH'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksTables 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksTables'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksTables'
      displayName: 'DatabricksTables'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksUnityCatalog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksUnityCatalog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksUnityCatalog'
      displayName: 'DatabricksUnityCatalog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksVectorSearch 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksVectorSearch'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksVectorSearch'
      displayName: 'DatabricksVectorSearch'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksWebhookNotifications 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksWebhookNotifications'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksWebhookNotifications'
      displayName: 'DatabricksWebhookNotifications'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksWebTerminal 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksWebTerminal'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksWebTerminal'
      displayName: 'DatabricksWebTerminal'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksWorkspace 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksWorkspace'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksWorkspace'
      displayName: 'DatabricksWorkspace'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DatabricksWorkspaceFiles 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DatabricksWorkspaceFiles'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DatabricksWorkspaceFiles'
      displayName: 'DatabricksWorkspaceFiles'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DataSetOutput 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DataSetOutput'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DataSetOutput'
      displayName: 'DataSetOutput'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DataSetRuns 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DataSetRuns'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DataSetRuns'
      displayName: 'DataSetRuns'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DataTransferOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DataTransferOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DataTransferOperations'
      displayName: 'DataTransferOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DCRLogErrors 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DCRLogErrors'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DCRLogErrors'
      displayName: 'DCRLogErrors'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DCRLogTroubleshooting 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DCRLogTroubleshooting'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DCRLogTroubleshooting'
      displayName: 'DCRLogTroubleshooting'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DevCenterAgentHealthLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DevCenterAgentHealthLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DevCenterAgentHealthLogs'
      displayName: 'DevCenterAgentHealthLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DevCenterBillingEventLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DevCenterBillingEventLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DevCenterBillingEventLogs'
      displayName: 'DevCenterBillingEventLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DevCenterConnectionLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DevCenterConnectionLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DevCenterConnectionLogs'
      displayName: 'DevCenterConnectionLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DevCenterDiagnosticLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DevCenterDiagnosticLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DevCenterDiagnosticLogs'
      displayName: 'DevCenterDiagnosticLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DevCenterResourceOperationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DevCenterResourceOperationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DevCenterResourceOperationLogs'
      displayName: 'DevCenterResourceOperationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceBehaviorEntities 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceBehaviorEntities'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceBehaviorEntities'
      displayName: 'DeviceBehaviorEntities'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceBehaviorInfo 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceBehaviorInfo'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceBehaviorInfo'
      displayName: 'DeviceBehaviorInfo'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceCustomFileEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceCustomFileEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceCustomFileEvents'
      displayName: 'DeviceCustomFileEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceCustomImageLoadEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceCustomImageLoadEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceCustomImageLoadEvents'
      displayName: 'DeviceCustomImageLoadEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceCustomNetworkEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceCustomNetworkEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceCustomNetworkEvents'
      displayName: 'DeviceCustomNetworkEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceCustomProcessEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceCustomProcessEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceCustomProcessEvents'
      displayName: 'DeviceCustomProcessEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceCustomRegistryEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceCustomRegistryEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceCustomRegistryEvents'
      displayName: 'DeviceCustomRegistryEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DeviceCustomScriptEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DeviceCustomScriptEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DeviceCustomScriptEvents'
      displayName: 'DeviceCustomScriptEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DevOpsOperationsAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DevOpsOperationsAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DevOpsOperationsAudit'
      displayName: 'DevOpsOperationsAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DiscoveryBookshelfAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DiscoveryBookshelfAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DiscoveryBookshelfAuditLogs'
      displayName: 'DiscoveryBookshelfAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DiscoverySupercomputerAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DiscoverySupercomputerAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DiscoverySupercomputerAuditLogs'
      displayName: 'DiscoverySupercomputerAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DiscoveryWorkspaceAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DiscoveryWorkspaceAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DiscoveryWorkspaceAuditLogs'
      displayName: 'DiscoveryWorkspaceAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DNSQueryLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DNSQueryLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DNSQueryLogs'
      displayName: 'DNSQueryLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DragonCopilot 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DragonCopilot'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DragonCopilot'
      displayName: 'DragonCopilot'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DSMAzureBlobStorageLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DSMAzureBlobStorageLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DSMAzureBlobStorageLogs'
      displayName: 'DSMAzureBlobStorageLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DSMDataClassificationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DSMDataClassificationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DSMDataClassificationLogs'
      displayName: 'DSMDataClassificationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DSMDataLabelingLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DSMDataLabelingLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DSMDataLabelingLogs'
      displayName: 'DSMDataLabelingLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_DurableTaskSchedulerLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'DurableTaskSchedulerLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'DurableTaskSchedulerLogs'
      displayName: 'DurableTaskSchedulerLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EdgeActionConsoleLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EdgeActionConsoleLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EdgeActionConsoleLog'
      displayName: 'EdgeActionConsoleLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EdgeActionServiceLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EdgeActionServiceLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EdgeActionServiceLog'
      displayName: 'EdgeActionServiceLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EdgeSecurityEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EdgeSecurityEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EdgeSecurityEvents'
      displayName: 'EdgeSecurityEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNFailedHttpDataPlaneOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNFailedHttpDataPlaneOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNFailedHttpDataPlaneOperations'
      displayName: 'EGNFailedHttpDataPlaneOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNFailedMqttConnections 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNFailedMqttConnections'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNFailedMqttConnections'
      displayName: 'EGNFailedMqttConnections'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNFailedMqttPublishedMessages 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNFailedMqttPublishedMessages'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNFailedMqttPublishedMessages'
      displayName: 'EGNFailedMqttPublishedMessages'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNFailedMqttSubscriptions 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNFailedMqttSubscriptions'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNFailedMqttSubscriptions'
      displayName: 'EGNFailedMqttSubscriptions'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNMqttDisconnections 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNMqttDisconnections'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNMqttDisconnections'
      displayName: 'EGNMqttDisconnections'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNSuccessfulHttpDataPlaneOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNSuccessfulHttpDataPlaneOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNSuccessfulHttpDataPlaneOperations'
      displayName: 'EGNSuccessfulHttpDataPlaneOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EGNSuccessfulMqttConnections 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EGNSuccessfulMqttConnections'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EGNSuccessfulMqttConnections'
      displayName: 'EGNSuccessfulMqttConnections'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_EnrichedMicrosoft365AuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'EnrichedMicrosoft365AuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'EnrichedMicrosoft365AuditLogs'
      displayName: 'EnrichedMicrosoft365AuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ETWEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ETWEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ETWEvent'
      displayName: 'ETWEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Event 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Event'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Event'
      displayName: 'Event'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ExchangeAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ExchangeAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ExchangeAssessmentRecommendation'
      displayName: 'ExchangeAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ExchangeOnlineAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ExchangeOnlineAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ExchangeOnlineAssessmentRecommendation'
      displayName: 'ExchangeOnlineAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_FailedIngestion 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'FailedIngestion'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'FailedIngestion'
      displayName: 'FailedIngestion'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_FunctionAppLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'FunctionAppLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'FunctionAppLogs'
      displayName: 'FunctionAppLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_GraphNotificationsActivityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'GraphNotificationsActivityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'GraphNotificationsActivityLogs'
      displayName: 'GraphNotificationsActivityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightAmbariClusterAlerts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightAmbariClusterAlerts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightAmbariClusterAlerts'
      displayName: 'HDInsightAmbariClusterAlerts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightAmbariSystemMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightAmbariSystemMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightAmbariSystemMetrics'
      displayName: 'HDInsightAmbariSystemMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightGatewayAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightGatewayAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightGatewayAuditLogs'
      displayName: 'HDInsightGatewayAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHadoopAndYarnLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHadoopAndYarnLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHadoopAndYarnLogs'
      displayName: 'HDInsightHadoopAndYarnLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHadoopAndYarnMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHadoopAndYarnMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHadoopAndYarnMetrics'
      displayName: 'HDInsightHadoopAndYarnMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHBaseLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHBaseLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHBaseLogs'
      displayName: 'HDInsightHBaseLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHBaseMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHBaseMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHBaseMetrics'
      displayName: 'HDInsightHBaseMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHiveAndLLAPLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHiveAndLLAPLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHiveAndLLAPLogs'
      displayName: 'HDInsightHiveAndLLAPLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHiveAndLLAPMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHiveAndLLAPMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHiveAndLLAPMetrics'
      displayName: 'HDInsightHiveAndLLAPMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHiveQueryAppStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHiveQueryAppStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHiveQueryAppStats'
      displayName: 'HDInsightHiveQueryAppStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightHiveTezAppStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightHiveTezAppStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightHiveTezAppStats'
      displayName: 'HDInsightHiveTezAppStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightJupyterNotebookEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightJupyterNotebookEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightJupyterNotebookEvents'
      displayName: 'HDInsightJupyterNotebookEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightKafkaLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightKafkaLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightKafkaLogs'
      displayName: 'HDInsightKafkaLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightKafkaMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightKafkaMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightKafkaMetrics'
      displayName: 'HDInsightKafkaMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightKafkaServerLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightKafkaServerLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightKafkaServerLog'
      displayName: 'HDInsightKafkaServerLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightOozieLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightOozieLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightOozieLogs'
      displayName: 'HDInsightOozieLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightRangerAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightRangerAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightRangerAuditLogs'
      displayName: 'HDInsightRangerAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSecurityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSecurityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSecurityLogs'
      displayName: 'HDInsightSecurityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkApplicationEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkApplicationEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkApplicationEvents'
      displayName: 'HDInsightSparkApplicationEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkBlockManagerEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkBlockManagerEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkBlockManagerEvents'
      displayName: 'HDInsightSparkBlockManagerEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkEnvironmentEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkEnvironmentEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkEnvironmentEvents'
      displayName: 'HDInsightSparkEnvironmentEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkExecutorEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkExecutorEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkExecutorEvents'
      displayName: 'HDInsightSparkExecutorEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkExtraEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkExtraEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkExtraEvents'
      displayName: 'HDInsightSparkExtraEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkJobEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkJobEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkJobEvents'
      displayName: 'HDInsightSparkJobEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkLogs'
      displayName: 'HDInsightSparkLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkSQLExecutionEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkSQLExecutionEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkSQLExecutionEvents'
      displayName: 'HDInsightSparkSQLExecutionEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkStageEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkStageEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkStageEvents'
      displayName: 'HDInsightSparkStageEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkStageTaskAccumulables 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkStageTaskAccumulables'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkStageTaskAccumulables'
      displayName: 'HDInsightSparkStageTaskAccumulables'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightSparkTaskEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightSparkTaskEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightSparkTaskEvents'
      displayName: 'HDInsightSparkTaskEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightStormLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightStormLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightStormLogs'
      displayName: 'HDInsightStormLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightStormMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightStormMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightStormMetrics'
      displayName: 'HDInsightStormMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HDInsightStormTopologyMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HDInsightStormTopologyMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HDInsightStormTopologyMetrics'
      displayName: 'HDInsightStormTopologyMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HealthStateChangeEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HealthStateChangeEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HealthStateChangeEvent'
      displayName: 'HealthStateChangeEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Heartbeat 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Heartbeat'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Heartbeat'
      displayName: 'Heartbeat'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBAutovacuumStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBAutovacuumStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBAutovacuumStats'
      displayName: 'HorizonDBAutovacuumStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBPgStatActivitySessions 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBPgStatActivitySessions'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBPgStatActivitySessions'
      displayName: 'HorizonDBPgStatActivitySessions'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBQueryStoreQueryText 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBQueryStoreQueryText'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBQueryStoreQueryText'
      displayName: 'HorizonDBQueryStoreQueryText'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBQueryStoreRuntimeStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBQueryStoreRuntimeStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBQueryStoreRuntimeStats'
      displayName: 'HorizonDBQueryStoreRuntimeStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBQueryStoreWaitsStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBQueryStoreWaitsStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBQueryStoreWaitsStats'
      displayName: 'HorizonDBQueryStoreWaitsStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBServerLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBServerLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBServerLogs'
      displayName: 'HorizonDBServerLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_HorizonDBTransactionsStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'HorizonDBTransactionsStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'HorizonDBTransactionsStats'
      displayName: 'HorizonDBTransactionsStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_InsightsMetrics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'InsightsMetrics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'InsightsMetrics'
      displayName: 'InsightsMetrics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_IntuneAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'IntuneAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'IntuneAuditLogs'
      displayName: 'IntuneAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_IntuneDeviceComplianceOrg 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'IntuneDeviceComplianceOrg'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'IntuneDeviceComplianceOrg'
      displayName: 'IntuneDeviceComplianceOrg'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_IntuneDevices 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'IntuneDevices'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'IntuneDevices'
      displayName: 'IntuneDevices'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_IntuneOperationalLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'IntuneOperationalLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'IntuneOperationalLogs'
      displayName: 'IntuneOperationalLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubeEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubeEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubeEvents'
      displayName: 'KubeEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubeHealth 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubeHealth'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubeHealth'
      displayName: 'KubeHealth'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubeMonAgentEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubeMonAgentEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubeMonAgentEvents'
      displayName: 'KubeMonAgentEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubeNodeInventory 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubeNodeInventory'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubeNodeInventory'
      displayName: 'KubeNodeInventory'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubePodInventory 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubePodInventory'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubePodInventory'
      displayName: 'KubePodInventory'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubePVInventory 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubePVInventory'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubePVInventory'
      displayName: 'KubePVInventory'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_KubeServices 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'KubeServices'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'KubeServices'
      displayName: 'KubeServices'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LAJobLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LAJobLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LAJobLogs'
      displayName: 'LAJobLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LAQueryLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LAQueryLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LAQueryLogs'
      displayName: 'LAQueryLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LASummaryLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LASummaryLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LASummaryLogs'
      displayName: 'LASummaryLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LedgerTransactionLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LedgerTransactionLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LedgerTransactionLogs'
      displayName: 'LedgerTransactionLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LedgerUserDefinedLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LedgerUserDefinedLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LedgerUserDefinedLogs'
      displayName: 'LedgerUserDefinedLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LIATrackingEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LIATrackingEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LIATrackingEvents'
      displayName: 'LIATrackingEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_LogicAppWorkflowRuntime 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'LogicAppWorkflowRuntime'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'LogicAppWorkflowRuntime'
      displayName: 'LogicAppWorkflowRuntime'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MCCEventLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MCCEventLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MCCEventLogs'
      displayName: 'MCCEventLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MCVPAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MCVPAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MCVPAuditLogs'
      displayName: 'MCVPAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MCVPOperationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MCVPOperationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MCVPOperationLogs'
      displayName: 'MCVPOperationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDCDetectionDNSEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDCDetectionDNSEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDCDetectionDNSEvents'
      displayName: 'MDCDetectionDNSEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDCDetectionFimEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDCDetectionFimEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDCDetectionFimEvents'
      displayName: 'MDCDetectionFimEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDCDetectionGatingValidationEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDCDetectionGatingValidationEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDCDetectionGatingValidationEvents'
      displayName: 'MDCDetectionGatingValidationEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDCDetectionK8SApiEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDCDetectionK8SApiEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDCDetectionK8SApiEvents'
      displayName: 'MDCDetectionK8SApiEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDCDetectionProcessV2Events 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDCDetectionProcessV2Events'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDCDetectionProcessV2Events'
      displayName: 'MDCDetectionProcessV2Events'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDCFileIntegrityMonitoringEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDCFileIntegrityMonitoringEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDCFileIntegrityMonitoringEvents'
      displayName: 'MDCFileIntegrityMonitoringEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDECustomCollectionDeviceFileEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDECustomCollectionDeviceFileEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDECustomCollectionDeviceFileEvents'
      displayName: 'MDECustomCollectionDeviceFileEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MDPResourceLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MDPResourceLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MDPResourceLog'
      displayName: 'MDPResourceLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MeshControlPlane 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MeshControlPlane'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MeshControlPlane'
      displayName: 'MeshControlPlane'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftAzureBastionAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftAzureBastionAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftAzureBastionAuditLogs'
      displayName: 'MicrosoftAzureBastionAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftDataShareReceivedSnapshotLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftDataShareReceivedSnapshotLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftDataShareReceivedSnapshotLog'
      displayName: 'MicrosoftDataShareReceivedSnapshotLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftDataShareSentSnapshotLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftDataShareSentSnapshotLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftDataShareSentSnapshotLog'
      displayName: 'MicrosoftDataShareSentSnapshotLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftDataShareShareLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftDataShareShareLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftDataShareShareLog'
      displayName: 'MicrosoftDataShareShareLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftGraphActivityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftGraphActivityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftGraphActivityLogs'
      displayName: 'MicrosoftGraphActivityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftGraphPolicyLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftGraphPolicyLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftGraphPolicyLogs'
      displayName: 'MicrosoftGraphPolicyLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftHealthcareApisAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftHealthcareApisAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftHealthcareApisAuditLogs'
      displayName: 'MicrosoftHealthcareApisAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MicrosoftServicePrincipalSignInLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MicrosoftServicePrincipalSignInLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MicrosoftServicePrincipalSignInLogs'
      displayName: 'MicrosoftServicePrincipalSignInLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MNFDeviceUpdates 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MNFDeviceUpdates'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MNFDeviceUpdates'
      displayName: 'MNFDeviceUpdates'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MNFSystemSessionHistoryUpdates 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MNFSystemSessionHistoryUpdates'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MNFSystemSessionHistoryUpdates'
      displayName: 'MNFSystemSessionHistoryUpdates'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MNFSystemStateMessageUpdates 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MNFSystemStateMessageUpdates'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MNFSystemStateMessageUpdates'
      displayName: 'MNFSystemStateMessageUpdates'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MPCAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MPCAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MPCAuditLogs'
      displayName: 'MPCAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MPCIngestionLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MPCIngestionLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MPCIngestionLogs'
      displayName: 'MPCIngestionLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MySqlAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MySqlAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MySqlAuditLogs'
      displayName: 'MySqlAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_MySqlSlowLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'MySqlSlowLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'MySqlSlowLogs'
      displayName: 'MySqlSlowLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NatGatewayFlowlogsV1 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NatGatewayFlowlogsV1'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NatGatewayFlowlogsV1'
      displayName: 'NatGatewayFlowlogsV1'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCBMBreakGlassAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCBMBreakGlassAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCBMBreakGlassAuditLogs'
      displayName: 'NCBMBreakGlassAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCBMSecurityDefenderLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCBMSecurityDefenderLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCBMSecurityDefenderLogs'
      displayName: 'NCBMSecurityDefenderLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCBMSecurityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCBMSecurityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCBMSecurityLogs'
      displayName: 'NCBMSecurityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCBMSystemLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCBMSystemLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCBMSystemLogs'
      displayName: 'NCBMSystemLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCCIDRACLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCCIDRACLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCCIDRACLogs'
      displayName: 'NCCIDRACLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCCKubernetesAPIAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCCKubernetesAPIAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCCKubernetesAPIAuditLogs'
      displayName: 'NCCKubernetesAPIAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCCKubernetesLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCCKubernetesLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCCKubernetesLogs'
      displayName: 'NCCKubernetesLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCCPlatformOperationsLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCCPlatformOperationsLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCCPlatformOperationsLogs'
      displayName: 'NCCPlatformOperationsLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCCVMOrchestrationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCCVMOrchestrationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCCVMOrchestrationLogs'
      displayName: 'NCCVMOrchestrationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCMClusterOperationsLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCMClusterOperationsLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCMClusterOperationsLogs'
      displayName: 'NCMClusterOperationsLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCSStorageAlerts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCSStorageAlerts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCSStorageAlerts'
      displayName: 'NCSStorageAlerts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCSStorageAudits 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCSStorageAudits'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCSStorageAudits'
      displayName: 'NCSStorageAudits'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NCSStorageLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NCSStorageLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NCSStorageLogs'
      displayName: 'NCSStorageLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NetworkAccessAlerts 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NetworkAccessAlerts'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NetworkAccessAlerts'
      displayName: 'NetworkAccessAlerts'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NetworkAccessConnectionEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NetworkAccessConnectionEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NetworkAccessConnectionEvents'
      displayName: 'NetworkAccessConnectionEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NetworkAccessGenerativeAIInsights 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NetworkAccessGenerativeAIInsights'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NetworkAccessGenerativeAIInsights'
      displayName: 'NetworkAccessGenerativeAIInsights'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NetworkAccessTraffic 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NetworkAccessTraffic'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NetworkAccessTraffic'
      displayName: 'NetworkAccessTraffic'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NginxUpstreamUpdateLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NginxUpstreamUpdateLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NginxUpstreamUpdateLogs'
      displayName: 'NginxUpstreamUpdateLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NGXOperationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NGXOperationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NGXOperationLogs'
      displayName: 'NGXOperationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NGXSecurityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NGXSecurityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NGXSecurityLogs'
      displayName: 'NGXSecurityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NSPAccessLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NSPAccessLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NSPAccessLogs'
      displayName: 'NSPAccessLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NTAInsights 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NTAInsights'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NTAInsights'
      displayName: 'NTAInsights'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NTAIpDetails 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NTAIpDetails'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NTAIpDetails'
      displayName: 'NTAIpDetails'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NTANetAnalytics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NTANetAnalytics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NTANetAnalytics'
      displayName: 'NTANetAnalytics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NTANspRuleRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NTANspRuleRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NTANspRuleRecommendation'
      displayName: 'NTANspRuleRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NTARuleRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NTARuleRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NTARuleRecommendation'
      displayName: 'NTARuleRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NTATopologyDetails 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NTATopologyDetails'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NTATopologyDetails'
      displayName: 'NTATopologyDetails'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWConnectionMonitorDNSResult 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWConnectionMonitorDNSResult'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWConnectionMonitorDNSResult'
      displayName: 'NWConnectionMonitorDNSResult'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWConnectionMonitorPathResult 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWConnectionMonitorPathResult'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWConnectionMonitorPathResult'
      displayName: 'NWConnectionMonitorPathResult'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWConnectionMonitorTestResult 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWConnectionMonitorTestResult'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWConnectionMonitorTestResult'
      displayName: 'NWConnectionMonitorTestResult'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWPacketCaptureDnsQuery 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWPacketCaptureDnsQuery'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWPacketCaptureDnsQuery'
      displayName: 'NWPacketCaptureDnsQuery'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWPacketCaptureHttpTransaction 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWPacketCaptureHttpTransaction'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWPacketCaptureHttpTransaction'
      displayName: 'NWPacketCaptureHttpTransaction'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWPacketCaptureNetworkSession 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWPacketCaptureNetworkSession'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWPacketCaptureNetworkSession'
      displayName: 'NWPacketCaptureNetworkSession'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_NWPacketCaptureTlsSession 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'NWPacketCaptureTlsSession'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'NWPacketCaptureTlsSession'
      displayName: 'NWPacketCaptureTlsSession'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ODSPFiles 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ODSPFiles'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ODSPFiles'
      displayName: 'ODSPFiles'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEPAirFlowTask 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEPAirFlowTask'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEPAirFlowTask'
      displayName: 'OEPAirFlowTask'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEPAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEPAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEPAuditLogs'
      displayName: 'OEPAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEPDataplaneLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEPDataplaneLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEPDataplaneLogs'
      displayName: 'OEPDataplaneLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEPElasticOperator 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEPElasticOperator'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEPElasticOperator'
      displayName: 'OEPElasticOperator'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEPElasticsearch 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEPElasticsearch'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEPElasticsearch'
      displayName: 'OEPElasticsearch'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEWAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEWAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEWAuditLogs'
      displayName: 'OEWAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEWExperimentAssignmentSummary 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEWExperimentAssignmentSummary'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEWExperimentAssignmentSummary'
      displayName: 'OEWExperimentAssignmentSummary'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEWExperimentScorecardMetricPairs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEWExperimentScorecardMetricPairs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEWExperimentScorecardMetricPairs'
      displayName: 'OEWExperimentScorecardMetricPairs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OEWExperimentScorecards 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OEWExperimentScorecards'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OEWExperimentScorecards'
      displayName: 'OEWExperimentScorecards'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OGOAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OGOAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OGOAuditLogs'
      displayName: 'OGOAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OLPSupplyChainEntityOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OLPSupplyChainEntityOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OLPSupplyChainEntityOperations'
      displayName: 'OLPSupplyChainEntityOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OLPSupplyChainEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OLPSupplyChainEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OLPSupplyChainEvents'
      displayName: 'OLPSupplyChainEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Operation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Operation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Operation'
      displayName: 'Operation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OracleCloudDatabase 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OracleCloudDatabase'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OracleCloudDatabase'
      displayName: 'OracleCloudDatabase'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OTelEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OTelEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OTelEvents'
      displayName: 'OTelEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OTelLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OTelLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OTelLogs'
      displayName: 'OTelLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OTelResources 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OTelResources'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OTelResources'
      displayName: 'OTelResources'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OTelSpans 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OTelSpans'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OTelSpans'
      displayName: 'OTelSpans'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OTelTraces 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OTelTraces'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OTelTraces'
      displayName: 'OTelTraces'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_OTelTracesAgent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'OTelTracesAgent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'OTelTracesAgent'
      displayName: 'OTelTracesAgent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PartnerRiskEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PartnerRiskEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PartnerRiskEvents'
      displayName: 'PartnerRiskEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PaymentHsmHardwareOperationAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PaymentHsmHardwareOperationAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PaymentHsmHardwareOperationAuditLogs'
      displayName: 'PaymentHsmHardwareOperationAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Perf 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Perf'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Perf'
      displayName: 'Perf'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PerfInsightsFindings 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PerfInsightsFindings'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PerfInsightsFindings'
      displayName: 'PerfInsightsFindings'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PerfInsightsImpactedResources 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PerfInsightsImpactedResources'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PerfInsightsImpactedResources'
      displayName: 'PerfInsightsImpactedResources'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PerfInsightsRun 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PerfInsightsRun'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PerfInsightsRun'
      displayName: 'PerfInsightsRun'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PFTitleAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PFTitleAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PFTitleAuditLogs'
      displayName: 'PFTitleAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLAutovacuumStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLAutovacuumStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLAutovacuumStats'
      displayName: 'PGSQLAutovacuumStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLDbTransactionsStats 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLDbTransactionsStats'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLDbTransactionsStats'
      displayName: 'PGSQLDbTransactionsStats'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLPgBouncer 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLPgBouncer'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLPgBouncer'
      displayName: 'PGSQLPgBouncer'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLPgStatActivitySessions 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLPgStatActivitySessions'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLPgStatActivitySessions'
      displayName: 'PGSQLPgStatActivitySessions'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLQueryStoreQueryText 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLQueryStoreQueryText'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLQueryStoreQueryText'
      displayName: 'PGSQLQueryStoreQueryText'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLQueryStoreRuntime 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLQueryStoreRuntime'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLQueryStoreRuntime'
      displayName: 'PGSQLQueryStoreRuntime'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLQueryStoreWaits 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLQueryStoreWaits'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLQueryStoreWaits'
      displayName: 'PGSQLQueryStoreWaits'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PGSQLServerLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PGSQLServerLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PGSQLServerLogs'
      displayName: 'PGSQLServerLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PowerBIDatasetsTenant 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PowerBIDatasetsTenant'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PowerBIDatasetsTenant'
      displayName: 'PowerBIDatasetsTenant'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PowerBIDatasetsWorkspace 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PowerBIDatasetsWorkspace'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PowerBIDatasetsWorkspace'
      displayName: 'PowerBIDatasetsWorkspace'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PreAuthenticationDiscoveryLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PreAuthenticationDiscoveryLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PreAuthenticationDiscoveryLogs'
      displayName: 'PreAuthenticationDiscoveryLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PurviewDataSensitivityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PurviewDataSensitivityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PurviewDataSensitivityLogs'
      displayName: 'PurviewDataSensitivityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PurviewScanStatusLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PurviewScanStatusLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PurviewScanStatusLogs'
      displayName: 'PurviewScanStatusLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_PurviewSecurityLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'PurviewSecurityLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'PurviewSecurityLogs'
      displayName: 'PurviewSecurityLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_QuantumProviderAccountDeviceOperationLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'QuantumProviderAccountDeviceOperationLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'QuantumProviderAccountDeviceOperationLogs'
      displayName: 'QuantumProviderAccountDeviceOperationLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_QuantumProviderAccountJobAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'QuantumProviderAccountJobAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'QuantumProviderAccountJobAuditLogs'
      displayName: 'QuantumProviderAccountJobAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_QuantumProviderAccountMessageAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'QuantumProviderAccountMessageAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'QuantumProviderAccountMessageAuditLogs'
      displayName: 'QuantumProviderAccountMessageAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_QuantumProviderAccountQueueAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'QuantumProviderAccountQueueAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'QuantumProviderAccountQueueAuditLogs'
      displayName: 'QuantumProviderAccountQueueAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_QuantumProviderAccountTargetAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'QuantumProviderAccountTargetAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'QuantumProviderAccountTargetAuditLogs'
      displayName: 'QuantumProviderAccountTargetAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_QuantumWorkspaceJobAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'QuantumWorkspaceJobAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'QuantumWorkspaceJobAuditLogs'
      displayName: 'QuantumWorkspaceJobAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_REDConnectionEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'REDConnectionEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'REDConnectionEvents'
      displayName: 'REDConnectionEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_RemoteNetworkHealthLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'RemoteNetworkHealthLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'RemoteNetworkHealthLogs'
      displayName: 'RemoteNetworkHealthLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ResourceManagementPublicAccessLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ResourceManagementPublicAccessLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ResourceManagementPublicAccessLogs'
      displayName: 'ResourceManagementPublicAccessLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_RetinaNetworkFlowLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'RetinaNetworkFlowLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'RetinaNetworkFlowLogs'
      displayName: 'RetinaNetworkFlowLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SCCMAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SCCMAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SCCMAssessmentRecommendation'
      displayName: 'SCCMAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SCGPoolExecutionLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SCGPoolExecutionLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SCGPoolExecutionLog'
      displayName: 'SCGPoolExecutionLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SCGPoolRequestLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SCGPoolRequestLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SCGPoolRequestLog'
      displayName: 'SCGPoolRequestLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SCOMAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SCOMAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SCOMAssessmentRecommendation'
      displayName: 'SCOMAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ServiceFabricOperationalEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ServiceFabricOperationalEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ServiceFabricOperationalEvent'
      displayName: 'ServiceFabricOperationalEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ServiceFabricReliableActorEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ServiceFabricReliableActorEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ServiceFabricReliableActorEvent'
      displayName: 'ServiceFabricReliableActorEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ServiceFabricReliableServiceEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ServiceFabricReliableServiceEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ServiceFabricReliableServiceEvent'
      displayName: 'ServiceFabricReliableServiceEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SfBAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SfBAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SfBAssessmentRecommendation'
      displayName: 'SfBAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SfBOnlineAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SfBOnlineAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SfBOnlineAssessmentRecommendation'
      displayName: 'SfBOnlineAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SharePointOnlineAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SharePointOnlineAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SharePointOnlineAssessmentRecommendation'
      displayName: 'SharePointOnlineAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SignalRServiceDiagnosticLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SignalRServiceDiagnosticLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SignalRServiceDiagnosticLogs'
      displayName: 'SignalRServiceDiagnosticLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SigninLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SigninLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SigninLogs'
      displayName: 'SigninLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SPAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SPAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SPAssessmentRecommendation'
      displayName: 'SPAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SQLAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SQLAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SQLAssessmentRecommendation'
      displayName: 'SQLAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SQLSecurityAuditEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SQLSecurityAuditEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SQLSecurityAuditEvents'
      displayName: 'SQLSecurityAuditEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageAntimalwareScanResults 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageAntimalwareScanResults'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageAntimalwareScanResults'
      displayName: 'StorageAntimalwareScanResults'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageBlobLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageBlobLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageBlobLogs'
      displayName: 'StorageBlobLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageCacheOperationEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageCacheOperationEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageCacheOperationEvents'
      displayName: 'StorageCacheOperationEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageCacheUpgradeEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageCacheUpgradeEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageCacheUpgradeEvents'
      displayName: 'StorageCacheUpgradeEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageCacheWarningEvents 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageCacheWarningEvents'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageCacheWarningEvents'
      displayName: 'StorageCacheWarningEvents'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageFileLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageFileLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageFileLogs'
      displayName: 'StorageFileLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageMalwareScanningResults 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageMalwareScanningResults'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageMalwareScanningResults'
      displayName: 'StorageMalwareScanningResults'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageMoverAuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageMoverAuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageMoverAuditLogs'
      displayName: 'StorageMoverAuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageMoverCopyLogsFailed 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageMoverCopyLogsFailed'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageMoverCopyLogsFailed'
      displayName: 'StorageMoverCopyLogsFailed'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageMoverCopyLogsTransferred 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageMoverCopyLogsTransferred'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageMoverCopyLogsTransferred'
      displayName: 'StorageMoverCopyLogsTransferred'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageMoverJobRunLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageMoverJobRunLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageMoverJobRunLogs'
      displayName: 'StorageMoverJobRunLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageQueueLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageQueueLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageQueueLogs'
      displayName: 'StorageQueueLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_StorageTableLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'StorageTableLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'StorageTableLogs'
      displayName: 'StorageTableLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SucceededIngestion 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SucceededIngestion'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SucceededIngestion'
      displayName: 'SucceededIngestion'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SVMPoolExecutionLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SVMPoolExecutionLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SVMPoolExecutionLog'
      displayName: 'SVMPoolExecutionLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SVMPoolRequestLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SVMPoolRequestLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SVMPoolRequestLog'
      displayName: 'SVMPoolRequestLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseBigDataPoolApplicationsEnded 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseBigDataPoolApplicationsEnded'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseBigDataPoolApplicationsEnded'
      displayName: 'SynapseBigDataPoolApplicationsEnded'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseBuiltinSqlPoolRequestsEnded 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseBuiltinSqlPoolRequestsEnded'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseBuiltinSqlPoolRequestsEnded'
      displayName: 'SynapseBuiltinSqlPoolRequestsEnded'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXCommand 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXCommand'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXCommand'
      displayName: 'SynapseDXCommand'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXFailedIngestion 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXFailedIngestion'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXFailedIngestion'
      displayName: 'SynapseDXFailedIngestion'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXIngestionBatching 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXIngestionBatching'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXIngestionBatching'
      displayName: 'SynapseDXIngestionBatching'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXQuery 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXQuery'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXQuery'
      displayName: 'SynapseDXQuery'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXSucceededIngestion 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXSucceededIngestion'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXSucceededIngestion'
      displayName: 'SynapseDXSucceededIngestion'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXTableDetails 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXTableDetails'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXTableDetails'
      displayName: 'SynapseDXTableDetails'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseDXTableUsageStatistics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseDXTableUsageStatistics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseDXTableUsageStatistics'
      displayName: 'SynapseDXTableUsageStatistics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseGatewayApiRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseGatewayApiRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseGatewayApiRequests'
      displayName: 'SynapseGatewayApiRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseIntegrationActivityRuns 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseIntegrationActivityRuns'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseIntegrationActivityRuns'
      displayName: 'SynapseIntegrationActivityRuns'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseIntegrationPipelineRuns 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseIntegrationPipelineRuns'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseIntegrationPipelineRuns'
      displayName: 'SynapseIntegrationPipelineRuns'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseIntegrationTriggerRuns 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseIntegrationTriggerRuns'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseIntegrationTriggerRuns'
      displayName: 'SynapseIntegrationTriggerRuns'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseLinkEvent 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseLinkEvent'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseLinkEvent'
      displayName: 'SynapseLinkEvent'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseRbacOperations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseRbacOperations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseRbacOperations'
      displayName: 'SynapseRbacOperations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseScopePoolScopeJobsEnded 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseScopePoolScopeJobsEnded'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseScopePoolScopeJobsEnded'
      displayName: 'SynapseScopePoolScopeJobsEnded'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseScopePoolScopeJobsStateChange 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseScopePoolScopeJobsStateChange'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseScopePoolScopeJobsStateChange'
      displayName: 'SynapseScopePoolScopeJobsStateChange'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseSqlPoolDmsWorkers 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseSqlPoolDmsWorkers'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseSqlPoolDmsWorkers'
      displayName: 'SynapseSqlPoolDmsWorkers'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseSqlPoolExecRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseSqlPoolExecRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseSqlPoolExecRequests'
      displayName: 'SynapseSqlPoolExecRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseSqlPoolRequestSteps 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseSqlPoolRequestSteps'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseSqlPoolRequestSteps'
      displayName: 'SynapseSqlPoolRequestSteps'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseSqlPoolSqlRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseSqlPoolSqlRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseSqlPoolSqlRequests'
      displayName: 'SynapseSqlPoolSqlRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_SynapseSqlPoolWaits 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'SynapseSqlPoolWaits'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'SynapseSqlPoolWaits'
      displayName: 'SynapseSqlPoolWaits'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Syslog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Syslog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Syslog'
      displayName: 'Syslog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_TOUserAudits 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'TOUserAudits'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'TOUserAudits'
      displayName: 'TOUserAudits'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_TOUserDiagnostics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'TOUserDiagnostics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'TOUserDiagnostics'
      displayName: 'TOUserDiagnostics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_TSIIngress 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'TSIIngress'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'TSIIngress'
      displayName: 'TSIIngress'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCClient 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCClient'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCClient'
      displayName: 'UCClient'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCClientReadinessStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCClientReadinessStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCClientReadinessStatus'
      displayName: 'UCClientReadinessStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCClientUpdateStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCClientUpdateStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCClientUpdateStatus'
      displayName: 'UCClientUpdateStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCDeviceAlert 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCDeviceAlert'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCDeviceAlert'
      displayName: 'UCDeviceAlert'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCDOAggregatedStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCDOAggregatedStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCDOAggregatedStatus'
      displayName: 'UCDOAggregatedStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCDOStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCDOStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCDOStatus'
      displayName: 'UCDOStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCServiceUpdateStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCServiceUpdateStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCServiceUpdateStatus'
      displayName: 'UCServiceUpdateStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_UCUpdateAlert 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'UCUpdateAlert'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'UCUpdateAlert'
      displayName: 'UCUpdateAlert'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Usage 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Usage'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 90
    plan: 'Analytics'
    schema: {
      name: 'Usage'
      displayName: 'Usage'
    }
    retentionInDays: 90
  }
}

resource workspaces_law_sdl_prod_01_name_VCoreMongoRequests 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VCoreMongoRequests'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VCoreMongoRequests'
      displayName: 'VCoreMongoRequests'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_VIAudit 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VIAudit'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VIAudit'
      displayName: 'VIAudit'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_VIIndexing 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VIIndexing'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VIIndexing'
      displayName: 'VIIndexing'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_VMBoundPort 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VMBoundPort'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VMBoundPort'
      displayName: 'VMBoundPort'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_VMComputer 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VMComputer'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VMComputer'
      displayName: 'VMComputer'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_VMConnection 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VMConnection'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VMConnection'
      displayName: 'VMConnection'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_VMProcess 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'VMProcess'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'VMProcess'
      displayName: 'VMProcess'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_W3CIISLog 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'W3CIISLog'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'W3CIISLog'
      displayName: 'W3CIISLog'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WebPubSubConnectivity 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WebPubSubConnectivity'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WebPubSubConnectivity'
      displayName: 'WebPubSubConnectivity'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WebPubSubHttpRequest 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WebPubSubHttpRequest'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WebPubSubHttpRequest'
      displayName: 'WebPubSubHttpRequest'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WebPubSubMessaging 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WebPubSubMessaging'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WebPubSubMessaging'
      displayName: 'WebPubSubMessaging'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Windows365AuditLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Windows365AuditLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Windows365AuditLogs'
      displayName: 'Windows365AuditLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Windows365CheckpointLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Windows365CheckpointLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Windows365CheckpointLogs'
      displayName: 'Windows365CheckpointLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Windows365ConnectionErrorLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Windows365ConnectionErrorLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Windows365ConnectionErrorLogs'
      displayName: 'Windows365ConnectionErrorLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Windows365ConnectionLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Windows365ConnectionLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Windows365ConnectionLogs'
      displayName: 'Windows365ConnectionLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_Windows365NetworkLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'Windows365NetworkLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'Windows365NetworkLogs'
      displayName: 'Windows365NetworkLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WindowsClientAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WindowsClientAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WindowsClientAssessmentRecommendation'
      displayName: 'WindowsClientAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WindowsServerAssessmentRecommendation 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WindowsServerAssessmentRecommendation'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WindowsServerAssessmentRecommendation'
      displayName: 'WindowsServerAssessmentRecommendation'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WorkloadDiagnosticLogs 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WorkloadDiagnosticLogs'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WorkloadDiagnosticLogs'
      displayName: 'WorkloadDiagnosticLogs'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WOUserAudits 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WOUserAudits'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WOUserAudits'
      displayName: 'WOUserAudits'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WOUserDiagnostics 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WOUserDiagnostics'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WOUserDiagnostics'
      displayName: 'WOUserDiagnostics'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDAgentHealthStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDAgentHealthStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDAgentHealthStatus'
      displayName: 'WVDAgentHealthStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDAutoscaleEvaluationPooled 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDAutoscaleEvaluationPooled'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDAutoscaleEvaluationPooled'
      displayName: 'WVDAutoscaleEvaluationPooled'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDCheckpoints 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDCheckpoints'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDCheckpoints'
      displayName: 'WVDCheckpoints'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDConnectionGraphicsDataPreview 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDConnectionGraphicsDataPreview'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDConnectionGraphicsDataPreview'
      displayName: 'WVDConnectionGraphicsDataPreview'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDConnectionNetworkData 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDConnectionNetworkData'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDConnectionNetworkData'
      displayName: 'WVDConnectionNetworkData'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDConnections 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDConnections'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDConnections'
      displayName: 'WVDConnections'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDErrors 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDErrors'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDErrors'
      displayName: 'WVDErrors'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDFeeds 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDFeeds'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDFeeds'
      displayName: 'WVDFeeds'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDHostRegistrations 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDHostRegistrations'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDHostRegistrations'
      displayName: 'WVDHostRegistrations'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDManagement 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDManagement'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDManagement'
      displayName: 'WVDManagement'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDMultiLinkAdd 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDMultiLinkAdd'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDMultiLinkAdd'
      displayName: 'WVDMultiLinkAdd'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_WVDSessionHostManagement 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'WVDSessionHostManagement'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'WVDSessionHostManagement'
      displayName: 'WVDSessionHostManagement'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ZTSGraph 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ZTSGraph'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ZTSGraph'
      displayName: 'ZTSGraph'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ZTSJobStatus 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ZTSJobStatus'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ZTSJobStatus'
      displayName: 'ZTSJobStatus'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ZTSMetadata 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ZTSMetadata'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ZTSMetadata'
      displayName: 'ZTSMetadata'
    }
    retentionInDays: 30
  }
}

resource workspaces_law_sdl_prod_01_name_ZTSRequest 'Microsoft.OperationalInsights/workspaces/tables@2026-03-01' = {
  parent: workspaces_law_sdl_prod_01_name_resource
  name: 'ZTSRequest'
  properties: {
    protectionLevel: 'General'
    totalRetentionInDays: 30
    plan: 'Analytics'
    schema: {
      name: 'ZTSRequest'
      displayName: 'ZTSRequest'
    }
    retentionInDays: 30
  }
}

resource storageAccounts_stsdlprod01_name_default 'Microsoft.Storage/storageAccounts/blobServices@2026-06-01' = {
  parent: storageAccounts_stsdlprod01_name_resource
  name: 'default'
  sku: {
    name: 'Standard_LRS'
    tier: 'Standard'
  }
  properties: {
    staticWebsite: {
      enabled: false
    }
    containerDeleteRetentionPolicy: {
      enabled: true
      days: 30
    }
    cors: {
      corsRules: []
    }
    deleteRetentionPolicy: {
      allowPermanentDelete: false
      enabled: true
      days: 30
    }
    isVersioningEnabled: true
  }
}

resource Microsoft_Storage_storageAccounts_fileServices_storageAccounts_stsdlprod01_name_default 'Microsoft.Storage/storageAccounts/fileServices@2026-06-01' = {
  parent: storageAccounts_stsdlprod01_name_resource
  name: 'default'
  sku: {
    name: 'Standard_LRS'
    tier: 'Standard'
  }
  properties: {
    protocolSettings: {
      smb: {
        encryptionInTransit: {
          required: true
        }
      }
    }
    cors: {
      corsRules: []
    }
    shareDeleteRetentionPolicy: {
      enabled: true
      days: 7
    }
  }
}

resource Microsoft_Storage_storageAccounts_queueServices_storageAccounts_stsdlprod01_name_default 'Microsoft.Storage/storageAccounts/queueServices@2026-06-01' = {
  parent: storageAccounts_stsdlprod01_name_resource
  name: 'default'
  properties: {
    cors: {
      corsRules: []
    }
  }
}

resource Microsoft_Storage_storageAccounts_tableServices_storageAccounts_stsdlprod01_name_default 'Microsoft.Storage/storageAccounts/tableServices@2026-06-01' = {
  parent: storageAccounts_stsdlprod01_name_resource
  name: 'default'
  properties: {
    cors: {
      corsRules: []
    }
  }
}

resource sites_app_sdl_internal_01_name_ftp 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: 'ftp'
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  properties: {
    allow: false
  }
}

resource sites_app_sdl_prod_1_name_ftp 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: 'ftp'
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  properties: {
    allow: false
  }
}

resource sites_app_sdl_internal_01_name_scm 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: 'scm'
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  properties: {
    allow: false
  }
}

resource sites_app_sdl_prod_1_name_scm 'Microsoft.Web/sites/basicPublishingCredentialsPolicies@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: 'scm'
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  properties: {
    allow: false
  }
}

resource sites_app_sdl_internal_01_name_web 'Microsoft.Web/sites/config@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: 'web'
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  properties: {
    numberOfWorkers: 1
    defaultDocuments: [
      'Default.htm'
      'Default.html'
      'Default.asp'
      'index.htm'
      'index.html'
      'iisstart.htm'
      'default.aspx'
      'index.php'
      'hostingstart.html'
    ]
    netFrameworkVersion: 'v4.0'
    linuxFxVersion: 'PYTHON|3.12'
    requestTracingEnabled: false
    remoteDebuggingEnabled: false
    remoteDebuggingVersion: 'VS2022'
    httpLoggingEnabled: false
    acrUseManagedIdentityCreds: false
    logsDirectorySizeLimit: 35
    detailedErrorLoggingEnabled: false
    publishingUsername: 'REDACTED'
    scmType: 'None'
    use32BitWorkerProcess: true
    webSocketsEnabled: false
    alwaysOn: true
    appCommandLine: 'gunicorn -w 1 -k uvicorn.workers.UvicornWorker app.main:app --bind=0.0.0.0:8000 --timeout 120 --forwarded-allow-ips="*"'
    managedPipelineMode: 'Integrated'
    virtualApplications: [
      {
        virtualPath: '/'
        physicalPath: 'site\\wwwroot'
        preloadEnabled: true
      }
    ]
    loadBalancing: 'LeastRequests'
    experiments: {
      rampUpRules: []
    }
    autoHealEnabled: false
    vnetName: '1955dacd-6b63-470d-ab57-d5e00d90746d_snet-appsvc'
    vnetRouteAllEnabled: false
    vnetPrivatePortsCount: 0
    publicNetworkAccess: 'Disabled'
    localMySqlEnabled: false
    managedServiceIdentityId: 1548
    ipSecurityRestrictions: [
      {
        ipAddress: 'Any'
        action: 'Allow'
        priority: 2147483647
        name: 'Allow all'
        description: 'Allow all access'
      }
    ]
    ipSecurityRestrictionsDefaultAction: 'Allow'
    scmIpSecurityRestrictions: [
      {
        ipAddress: 'Any'
        action: 'Allow'
        priority: 2147483647
        name: 'Allow all'
        description: 'Allow all access'
      }
    ]
    scmIpSecurityRestrictionsDefaultAction: 'Allow'
    scmIpSecurityRestrictionsUseMain: false
    http20Enabled: false
    minTlsVersion: '1.2'
    scmMinTlsVersion: '1.2'
    ftpsState: 'Disabled'
    preWarmedInstanceCount: 0
    elasticWebAppScaleLimit: 0
    functionsRuntimeScaleMonitoringEnabled: false
    minimumElasticInstanceCount: 1
    azureStorageAccounts: {}
    http20ProxyFlag: 0
  }
}

resource sites_app_sdl_prod_1_name_web 'Microsoft.Web/sites/config@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: 'web'
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  properties: {
    numberOfWorkers: 1
    defaultDocuments: [
      'Default.htm'
      'Default.html'
      'Default.asp'
      'index.htm'
      'index.html'
      'iisstart.htm'
      'default.aspx'
      'index.php'
      'hostingstart.html'
    ]
    netFrameworkVersion: 'v4.0'
    linuxFxVersion: 'PYTHON|3.12'
    requestTracingEnabled: false
    remoteDebuggingEnabled: false
    remoteDebuggingVersion: 'VS2022'
    httpLoggingEnabled: false
    acrUseManagedIdentityCreds: false
    logsDirectorySizeLimit: 35
    detailedErrorLoggingEnabled: false
    publishingUsername: 'REDACTED'
    scmType: 'None'
    use32BitWorkerProcess: true
    webSocketsEnabled: false
    alwaysOn: true
    appCommandLine: 'gunicorn -w 1 -k uvicorn.workers.UvicornWorker app.main:app --bind=0.0.0.0:8000 --timeout 120 --forwarded-allow-ips="*"'
    managedPipelineMode: 'Integrated'
    virtualApplications: [
      {
        virtualPath: '/'
        physicalPath: 'site\\wwwroot'
        preloadEnabled: true
      }
    ]
    loadBalancing: 'LeastRequests'
    experiments: {
      rampUpRules: []
    }
    autoHealEnabled: false
    vnetName: '1955dacd-6b63-470d-ab57-d5e00d90746d_snet-appsvc'
    vnetRouteAllEnabled: false
    vnetPrivatePortsCount: 0
    publicNetworkAccess: 'Enabled'
    localMySqlEnabled: false
    managedServiceIdentityId: 975
    ipSecurityRestrictions: [
      {
        ipAddress: 'Any'
        action: 'Allow'
        priority: 2147483647
        name: 'Allow all'
        description: 'Allow all access'
      }
    ]
    scmIpSecurityRestrictions: [
      {
        ipAddress: 'Any'
        action: 'Allow'
        priority: 2147483647
        name: 'Allow all'
        description: 'Allow all access'
      }
    ]
    scmIpSecurityRestrictionsUseMain: false
    http20Enabled: false
    minTlsVersion: '1.2'
    scmMinTlsVersion: '1.2'
    ftpsState: 'Disabled'
    preWarmedInstanceCount: 0
    elasticWebAppScaleLimit: 0
    functionsRuntimeScaleMonitoringEnabled: false
    minimumElasticInstanceCount: 1
    azureStorageAccounts: {}
    http20ProxyFlag: 0
  }
}

resource sites_app_sdl_internal_01_name_2645dde6_e5c4_4f58_87bb_b697a4e07968 'Microsoft.Web/sites/deployments@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: '2645dde6-e5c4-4f58-87bb-b697a4e07968'
  location: 'West US 3'
  properties: {
    status: 4
    author_email: 'N/A'
    author: 'N/A'
    deployer: 'OneDeploy'
    message: 'OneDeploy'
    start_time: '2026-12-02T18:15:07.1916241Z'
    end_time: '2026-12-02T18:17:16.782672Z'
    active: true
  }
}

resource sites_app_sdl_prod_1_name_32fdee1a_14fb_4ac6_acba_bd64e19e3141 'Microsoft.Web/sites/deployments@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: '32fdee1a-14fb-4ac6-acba-bd64e19e3141'
  location: 'West US 3'
  properties: {
    status: 4
    author_email: 'N/A'
    author: 'N/A'
    deployer: 'OneDeploy'
    message: 'OneDeploy'
    start_time: '2026-11-30T21:03:56.3618274Z'
    end_time: '2026-11-30T21:07:02.7891595Z'
    active: false
  }
}

resource sites_app_sdl_prod_1_name_d2796bc1_e475_4cf4_9f97_fe30c735b774 'Microsoft.Web/sites/deployments@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: 'd2796bc1-e475-4cf4-9f97-fe30c735b774'
  location: 'West US 3'
  properties: {
    status: 4
    author_email: 'N/A'
    author: 'N/A'
    deployer: 'OneDeploy'
    message: 'OneDeploy'
    start_time: '2026-12-02T18:51:47.3512103Z'
    end_time: '2026-12-02T18:54:33.1280652Z'
    active: true
  }
}

resource sites_app_sdl_internal_01_name_sites_app_sdl_internal_01_name_hsgddcc2fmh9hjeh_westus3_01_azurewebsites_net 'Microsoft.Web/sites/hostNameBindings@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: '${sites_app_sdl_internal_01_name}-hsgddcc2fmh9hjeh.westus3-01.azurewebsites.net'
  location: 'West US 3'
  properties: {
    siteName: 'app-sdl-internal-01'
    hostNameType: 'Verified'
  }
}

resource sites_app_sdl_prod_1_name_sites_app_sdl_prod_1_name_bkcjdkhuh4ghbzga_westus3_01_azurewebsites_net 'Microsoft.Web/sites/hostNameBindings@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: '${sites_app_sdl_prod_1_name}-bkcjdkhuh4ghbzga.westus3-01.azurewebsites.net'
  location: 'West US 3'
  properties: {
    siteName: 'app-sdl-prod-1'
    hostNameType: 'Verified'
  }
}

resource sites_app_sdl_internal_01_name_pe_sdl_internal_01_a69740bb_77c8_4a85_a74a_4c04d3dbcab0 'Microsoft.Web/sites/privateEndpointConnections@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: 'pe-sdl-internal-01-a69740bb-77c8-4a85-a74a-4c04d3dbcab0'
  location: 'West US 3'
  properties: {
    privateEndpoint: {}
    privateLinkServiceConnectionState: {
      status: 'Approved'
      actionsRequired: 'None'
    }
    ipAddresses: [
      '10.10.1.5'
    ]
  }
}

resource flexibleServers_psql_sdl_prod_019_name_resource 'Microsoft.DBforPostgreSQL/flexibleServers@2026-04-01-preview' = {
  name: flexibleServers_psql_sdl_prod_019_name
  location: 'West US 3'
  sku: {
    name: 'Standard_B2ats_v2'
    tier: 'Burstable'
  }
  properties: {
    dataEncryption: {
      type: 'SystemManaged'
    }
    replica: {
      role: 'Primary'
    }
    storage: {
      type: 'Premium_LRS'
      iops: 120
      tier: 'P4'
      storageSizeGB: 32
      autoGrow: 'Disabled'
    }
    network: {
      publicNetworkAccess: 'Disabled'
      delegatedSubnetResourceId: virtualNetworks_vnet_sdl_prod_1_name_snet_data.id
      privateDnsZoneArmResourceId: privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_resource.id
    }
    authConfig: {
      activeDirectoryAuth: 'Disabled'
      passwordAuth: 'Enabled'
    }
    version: '18'
    administratorLogin: 'sqladmin'
    availabilityZone: '1'
    backup: {
      backupRetentionDays: 7
      geoRedundantBackup: 'Disabled'
    }
    highAvailability: {
      mode: 'Disabled'
    }
    maintenanceWindow: {
      customWindow: 'Disabled'
      dayOfWeek: 0
      startHour: 0
      startMinute: 0
    }
    replicationRole: 'Primary'
  }
}

resource connections_sdl_con_01_name_resource 'Microsoft.Network/connections@2025-09-01' = {
  name: connections_sdl_con_01_name
  location: 'westus3'
  properties: {
    virtualNetworkGateway1: {
      id: virtualNetworkGateways_vpn_gw_01_name_resource.id
      properties: {}
    }
    localNetworkGateway2: {
      id: localNetworkGateways_lng_gw_01_name_resource.id
      properties: {}
    }
    connectionType: 'IPsec'
    connectionProtocol: 'IKEv2'
    routingWeight: 0
    authenticationType: 'PSK'
    enableBgp: false
    useLocalAzureIpAddress: false
    usePolicyBasedTrafficSelectors: false
    ipsecPolicies: [
      {
        saLifeTimeSeconds: 27000
        saDataSizeKilobytes: 0
        ipsecEncryption: 'AES256'
        ipsecIntegrity: 'SHA256'
        ikeEncryption: 'AES256'
        ikeIntegrity: 'SHA256'
        dhGroup: 'DHGroup2'
        pfsGroup: 'PFS2'
      }
    ]
    trafficSelectorPolicies: []
    tunnelProperties: []
    expressRouteGatewayBypass: false
    enablePrivateLinkFastPath: false
    dpdTimeoutSeconds: 45
    connectionMode: 'Default'
    gatewayCustomBgpIpAddresses: []
    routingConfiguration: {}
  }
}

resource networkInterfaces_test_vm_01998_name_resource 'Microsoft.Network/networkInterfaces@2025-09-01' = {
  name: networkInterfaces_test_vm_01998_name
  location: 'westus3'
  kind: 'Regular'
  properties: {
    ipConfigurations: [
      {
        name: 'ipconfig1'
        id: '${networkInterfaces_test_vm_01998_name_resource.id}/ipConfigurations/ipconfig1'
        properties: {
          privateIPAddress: '10.10.1.4'
          privateIPAllocationMethod: 'Dynamic'
          subnet: {
            id: virtualNetworks_vnet_sdl_prod_1_name_snet_app.id
          }
          primary: true
          privateIPAddressVersion: 'IPv4'
        }
      }
    ]
    dnsSettings: {
      dnsServers: []
    }
    enableAcceleratedNetworking: true
    enableIPForwarding: false
    disableTcpStateTracking: false
    networkSecurityGroup: {
      id: networkSecurityGroups_test_vm_01_nsg_name_resource.id
    }
    nicType: 'Standard'
    auxiliaryMode: 'None'
    auxiliarySku: 'None'
  }
}

resource privateDnsZones_privatelink_azurewebsites_net_name_fgrykobxqrs5q 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: privateDnsZones_privatelink_azurewebsites_net_name_resource
  name: 'fgrykobxqrs5q'
  location: 'global'
  properties: {
    registrationEnabled: false
    resolutionPolicy: 'Default'
    virtualNetwork: {
      id: virtualNetworks_vnet_sdl_prod_1_name_resource.id
    }
  }
}

resource privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_fgrykobxqrs5q 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: privateDnsZones_psql_sdl_prod_019_private_postgres_database_azure_com_name_resource
  name: 'fgrykobxqrs5q'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: {
      id: virtualNetworks_vnet_sdl_prod_1_name_resource.id
    }
  }
}

resource privateDnsZones_cryptiq_internal_name_link_sdl_ad_01 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: privateDnsZones_cryptiq_internal_name_resource
  name: 'link-sdl-ad-01'
  location: 'global'
  properties: {
    registrationEnabled: false
    virtualNetwork: {
      id: virtualNetworks_vnet_sdl_prod_1_name_resource.id
    }
  }
}

resource privateEndpoints_pe_sdl_internal_01_name_resource 'Microsoft.Network/privateEndpoints@2025-09-01' = {
  name: privateEndpoints_pe_sdl_internal_01_name
  location: 'westus3'
  properties: {
    privateLinkServiceConnections: [
      {
        name: privateEndpoints_pe_sdl_internal_01_name
        id: '${privateEndpoints_pe_sdl_internal_01_name_resource.id}/privateLinkServiceConnections/${privateEndpoints_pe_sdl_internal_01_name}'
        properties: {
          privateLinkServiceId: sites_app_sdl_internal_01_name_resource.id
          groupIds: [
            'sites'
          ]
          privateLinkServiceConnectionState: {
            status: 'Approved'
            actionsRequired: 'None'
          }
        }
      }
    ]
    manualPrivateLinkServiceConnections: []
    customNetworkInterfaceName: '${privateEndpoints_pe_sdl_internal_01_name}-nic'
    subnet: {
      id: virtualNetworks_vnet_sdl_prod_1_name_snet_app.id
    }
    ipConfigurations: []
    customDnsConfigs: []
    ipVersionType: 'IPv4'
  }
}

resource privateEndpoints_pe_sdl_internal_01_name_default 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2025-09-01' = {
  name: '${privateEndpoints_pe_sdl_internal_01_name}/default'
  properties: {
    privateDnsZoneConfigs: [
      {
        name: 'privatelink-azurewebsites-net'
        properties: {
          privateDnsZoneId: privateDnsZones_privatelink_azurewebsites_net_name_resource.id
        }
      }
    ]
  }
  dependsOn: [
    privateEndpoints_pe_sdl_internal_01_name_resource
  ]
}

resource virtualNetworkGateways_vpn_gw_01_name_resource 'Microsoft.Network/virtualNetworkGateways@2025-09-01' = {
  name: virtualNetworkGateways_vpn_gw_01_name
  location: 'westus3'
  properties: {
    enablePrivateIpAddress: false
    virtualNetworkGatewayMigrationStatus: {
      state: 'None'
      phase: 'None'
    }
    ipConfigurations: [
      {
        name: 'default'
        id: '${virtualNetworkGateways_vpn_gw_01_name_resource.id}/ipConfigurations/default'
        properties: {
          privateIPAllocationMethod: 'Dynamic'
          publicIPAddress: {
            id: publicIPAddresses_vpn_pip_name_resource.id
          }
          subnet: {
            id: virtualNetworks_vnet_sdl_prod_1_name_GatewaySubnet.id
          }
        }
      }
    ]
    natRules: []
    virtualNetworkGatewayPolicyGroups: []
    enableBgpRouteTranslationForNat: false
    disableIPSecReplayProtection: false
    sku: {
      name: 'VpnGw1AZ'
      tier: 'VpnGw1AZ'
    }
    gatewayType: 'Vpn'
    vpnType: 'RouteBased'
    enableBgp: false
    enableHighBandwidthVpnGateway: false
    activeActive: false
    bgpSettings: {
      asn: 65515
      bgpPeeringAddress: '10.10.0.30'
      peerWeight: 0
      bgpPeeringAddresses: [
        {
          ipconfigurationId: '${virtualNetworkGateways_vpn_gw_01_name_resource.id}/ipConfigurations/default'
          customBgpIpAddresses: []
        }
      ]
    }
    vpnGatewayGeneration: 'Generation2'
    allowRemoteVnetTraffic: false
    allowVirtualWanTraffic: false
  }
}

resource storageAccounts_stsdlprod01_name_default_attachments 'Microsoft.Storage/storageAccounts/blobServices/containers@2026-06-01' = {
  parent: storageAccounts_stsdlprod01_name_default
  name: 'attachments'
  properties: {
    immutableStorageWithVersioning: {
      enabled: false
    }
    defaultEncryptionScope: '$account-encryption-key'
    denyEncryptionScopeOverride: false
    publicAccess: 'None'
  }
  dependsOn: [
    storageAccounts_stsdlprod01_name_resource
  ]
}

resource sites_app_sdl_internal_01_name_resource 'Microsoft.Web/sites@2024-11-01' = {
  name: sites_app_sdl_internal_01_name
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  kind: 'app,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    enabled: true
    hostNameSslStates: [
      {
        name: '${sites_app_sdl_internal_01_name}-hsgddcc2fmh9hjeh.scm.westus3-01.azurewebsites.net'
        sslState: 'Disabled'
        hostType: 'Repository'
      }
      {
        name: '${sites_app_sdl_internal_01_name}-hsgddcc2fmh9hjeh.westus3-01.azurewebsites.net'
        sslState: 'Disabled'
        hostType: 'Standard'
      }
    ]
    serverFarmId: serverfarms_asp_sdl_prod_1_name_resource.id
    reserved: true
    isXenon: false
    hyperV: false
    dnsConfiguration: {}
    outboundVnetRouting: {
      allTraffic: false
      applicationTraffic: false
      contentShareTraffic: false
      imagePullTraffic: false
      backupRestoreTraffic: false
    }
    siteConfig: {
      numberOfWorkers: 1
      linuxFxVersion: 'PYTHON|3.12'
      acrUseManagedIdentityCreds: false
      alwaysOn: true
      http20Enabled: false
      functionAppScaleLimit: 0
      minimumElasticInstanceCount: 1
    }
    scmSiteAlsoStopped: false
    clientAffinityEnabled: false
    clientAffinityProxyEnabled: false
    clientCertEnabled: false
    clientCertMode: 'Required'
    hostNamesDisabled: false
    ipMode: 'IPv4'
    customDomainVerificationId: '8473DF52213ADE30DF5D1A2CD8FB0A1C6198D4867D66A3890554833267989591'
    containerSize: 0
    dailyMemoryTimeQuota: 0
    httpsOnly: true
    endToEndEncryptionEnabled: false
    redundancyMode: 'None'
    publicNetworkAccess: 'Disabled'
    storageAccountRequired: false
    virtualNetworkSubnetId: virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id
    keyVaultReferenceIdentity: 'SystemAssigned'
    autoGeneratedDomainNameLabelScope: 'TenantReuse'
    sshEnabled: true
  }
}

resource sites_app_sdl_prod_1_name_resource 'Microsoft.Web/sites@2024-11-01' = {
  name: sites_app_sdl_prod_1_name
  location: 'West US 3'
  tags: {
    'hidden-link: /app-insights-resource-id': '/subscriptions/84aca387-50e1-4e70-b135-a6007d286be2/resourceGroups/sdl-rg-01/providers/microsoft.insights/components/appi-sdl-prod-01'
  }
  kind: 'app,linux'
  identity: {
    type: 'SystemAssigned'
  }
  properties: {
    enabled: true
    hostNameSslStates: [
      {
        name: '${sites_app_sdl_prod_1_name}-bkcjdkhuh4ghbzga.scm.westus3-01.azurewebsites.net'
        sslState: 'Disabled'
        hostType: 'Repository'
      }
      {
        name: '${sites_app_sdl_prod_1_name}-bkcjdkhuh4ghbzga.westus3-01.azurewebsites.net'
        sslState: 'Disabled'
        hostType: 'Standard'
      }
    ]
    serverFarmId: serverfarms_asp_sdl_prod_1_name_resource.id
    reserved: true
    isXenon: false
    hyperV: false
    dnsConfiguration: {}
    outboundVnetRouting: {
      allTraffic: false
      applicationTraffic: false
      contentShareTraffic: false
      imagePullTraffic: false
      backupRestoreTraffic: false
    }
    siteConfig: {
      numberOfWorkers: 1
      linuxFxVersion: 'PYTHON|3.12'
      acrUseManagedIdentityCreds: false
      alwaysOn: true
      http20Enabled: false
      functionAppScaleLimit: 0
      minimumElasticInstanceCount: 1
    }
    scmSiteAlsoStopped: false
    clientAffinityEnabled: false
    clientAffinityProxyEnabled: false
    clientCertEnabled: false
    clientCertMode: 'Required'
    hostNamesDisabled: false
    ipMode: 'IPv4'
    customDomainVerificationId: '8473DF52213ADE30DF5D1A2CD8FB0A1C6198D4867D66A3890554833267989591'
    containerSize: 0
    dailyMemoryTimeQuota: 0
    httpsOnly: true
    endToEndEncryptionEnabled: false
    redundancyMode: 'None'
    publicNetworkAccess: 'Enabled'
    storageAccountRequired: false
    virtualNetworkSubnetId: virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id
    keyVaultReferenceIdentity: 'SystemAssigned'
    autoGeneratedDomainNameLabelScope: 'TenantReuse'
    sshEnabled: true
  }
}

resource sites_app_sdl_internal_01_name_1955dacd_6b63_470d_ab57_d5e00d90746d_snet_appsvc 'Microsoft.Web/sites/virtualNetworkConnections@2024-11-01' = {
  parent: sites_app_sdl_internal_01_name_resource
  name: '1955dacd-6b63-470d-ab57-d5e00d90746d_snet-appsvc'
  location: 'West US 3'
  properties: {
    vnetResourceId: virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id
    isSwift: true
  }
}

resource sites_app_sdl_prod_1_name_1955dacd_6b63_470d_ab57_d5e00d90746d_snet_appsvc 'Microsoft.Web/sites/virtualNetworkConnections@2024-11-01' = {
  parent: sites_app_sdl_prod_1_name_resource
  name: '1955dacd-6b63-470d-ab57-d5e00d90746d_snet-appsvc'
  location: 'West US 3'
  properties: {
    vnetResourceId: virtualNetworks_vnet_sdl_prod_1_name_snet_appsvc.id
    isSwift: true
  }
}
