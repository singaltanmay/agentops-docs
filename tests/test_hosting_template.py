import json
import subprocess
import unittest
from pathlib import Path


class HostingTemplateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.template = json.loads(subprocess.check_output([
            "az", "bicep", "build", "--file", str(root / "infra/main.bicep"), "--stdout",
        ], text=True))
        cls.module = next(
            resource for resource in cls.template["resources"]
            if resource["type"] == "Microsoft.Resources/deployments" and resource["name"] == "hosting"
        )
        cls.hosting = cls.module["properties"]["template"]

    def resource(self, kind):
        return next(r for r in self.hosting["resources"] if r["type"] == kind)

    def test_paid_hosting_is_opt_in(self):
        self.assertIs(self.template["parameters"]["deployHosting"]["defaultValue"], False)
        self.assertEqual(self.module["condition"], "[parameters('deployHosting')]")
        self.assertEqual(self.template["parameters"]["appImageDigest"]["defaultValue"], "")
        self.assertIs(
            self.template["parameters"]["allowDynamicClientIngress"]["defaultValue"], False
        )
        self.assertEqual(self.template["parameters"]["apiAuthClientId"]["defaultValue"], "")

    def test_registry_is_basic_without_password_or_anonymous_pull(self):
        registry = self.resource("Microsoft.ContainerRegistry/registries")
        self.assertEqual(registry["sku"]["name"], "Basic")
        self.assertIs(registry["properties"]["adminUserEnabled"], False)
        self.assertIs(registry["properties"]["anonymousPullEnabled"], False)

    def test_consumption_only_with_existing_workspace_diagnostics(self):
        environment = self.resource("Microsoft.App/managedEnvironments")
        self.assertEqual(environment["properties"]["workloadProfiles"], [
            {"name": "Consumption", "workloadProfileType": "Consumption"},
        ])
        self.assertEqual(
            environment["properties"]["appLogsConfiguration"], {"destination": "azure-monitor"}
        )
        diagnostics = self.resource("Microsoft.Insights/diagnosticSettings")
        self.assertEqual(diagnostics["properties"]["logAnalyticsDestinationType"], "Dedicated")
        self.assertEqual(
            {log["category"] for log in diagnostics["properties"]["logs"] if log["enabled"]},
            {"ContainerAppConsoleLogs", "ContainerAppSystemLogs", "ContainerAppHTTPLogs"},
        )

    def test_https_ingress_defaults_to_32_and_dynamic_access_requires_auth(self):
        app = self.resource("Microsoft.App/containerApps")
        ingress = app["properties"]["configuration"]["ingress"]
        self.assertIs(ingress["external"], True)
        self.assertIs(ingress["allowInsecure"], False)
        self.assertEqual(ingress["targetPort"], 8000)
        self.assertEqual(self.hosting["variables"]["sourceAllowRules"], [{
            "name": "approved-network",
            "ipAddressRange": "[format('{0}/32', parameters('allowedIngressIpv4'))]",
            "action": "Allow",
        }])
        self.assertEqual(
            ingress["ipSecurityRestrictions"],
            "[if(and(parameters('allowDynamicClientIngress'), "
            "not(empty(parameters('apiAuthClientId')))), createArray(), "
            "variables('sourceAllowRules'))]",
        )
        self.assertEqual(self.hosting["parameters"]["allowedIngressIpv4"]["minLength"], 7)
        self.assertEqual(self.hosting["parameters"]["allowedIngressIpv4"]["maxLength"], 15)

    def test_app_pins_digest_and_runtime_identity_with_bounded_scaling(self):
        app = self.resource("Microsoft.App/containerApps")
        self.assertEqual(app["condition"], "[not(empty(parameters('imageDigest')))]")
        self.assertEqual(app["identity"]["type"], "UserAssigned")
        self.assertEqual(app["properties"]["workloadProfileName"], "Consumption")
        template = app["properties"]["template"]
        self.assertEqual(template["scale"]["minReplicas"], 0)
        self.assertEqual(template["scale"]["maxReplicas"], 1)
        container = template["containers"][0]
        self.assertIn("/agentops-api@", container["image"])
        self.assertIn(container["resources"]["cpu"], [0.25, "[json('0.25')]"])
        self.assertEqual(container["resources"]["memory"], "0.5Gi")
        self.assertIn("variables('authenticationEnvironment')", container["env"])
        self.assertIn(
            "'AZURE_TOKEN_CREDENTIALS', 'value', 'ManagedIdentityCredential'", container["env"]
        )
        self.assertIn(
            "'AZURE_CLIENT_ID', 'value', parameters('appClientId')", container["env"]
        )
        authentication = self.hosting["variables"]["authenticationEnvironment"]
        self.assertEqual(
            authentication,
            "[if(not(empty(parameters('apiAuthClientId'))), createArray("
            "createObject('name', 'API_AUTH_CLIENT_ID', 'value', parameters('apiAuthClientId')), "
            "createObject('name', 'API_AUTH_TENANT_ID', 'value', parameters('apiAuthTenantId')), "
            "createObject('name', 'API_AUTH_ALLOWED_USER_ID', 'value', parameters('apiAuthAllowedUserId'))"
            "), createArray())]",
        )
        forwarding = self.module["properties"]["parameters"]
        self.assertEqual(forwarding["apiAuthTenantId"]["value"], "[subscription().tenantId]")
        self.assertEqual(forwarding["apiAuthAllowedUserId"]["value"], "[parameters('developerPrincipalId')]")
        for name in ("apiAuthClientId", "allowDynamicClientIngress"):
            self.assertEqual(forwarding[name]["value"], f"[parameters('{name}')]")
        self.assertEqual({probe["type"] for probe in container["probes"]}, {
            "Startup", "Readiness", "Liveness",
        })
        for probe in container["probes"]:
            self.assertEqual(probe["httpGet"], {"path": "/health", "port": 8000})
        self.assertEqual(
            app["properties"]["configuration"]["registries"][0]["identity"],
            "[parameters('appIdentityResourceId')]",
        )

    def test_only_scoped_registry_pull_and_telemetry_grants(self):
        roles = [r for r in self.hosting["resources"] if r["type"] == "Microsoft.Authorization/roleAssignments"]
        self.assertEqual(len(roles), 2)
        for role in roles:
            self.assertEqual(role["properties"]["principalType"], "ServicePrincipal")
            self.assertEqual(role["properties"]["principalId"], "[parameters('appPrincipalId')]")
            self.assertIn("scope", role)
        self.assertIn(
            "7f951dda-4ed3-4680-a7ca-43fe172d538d", self.hosting["variables"]["acrPullRoleId"]
        )
        self.assertIn(
            "3913510d-42f4-4e42-8a64-420c390055eb", self.hosting["variables"]["telemetryRoleId"]
        )

    def test_ui_hosting_is_opt_in_authenticated_and_has_only_image_pull_access(self):
        module = next(
            item for item in self.template["resources"]
            if item["type"] == "Microsoft.Resources/deployments" and item["name"] == "ui"
        )
        self.assertIn("deployHosting", module["condition"])
        self.assertIn("uiImageDigest", module["condition"])
        ui = module["properties"]["template"]
        app = next(item for item in ui["resources"] if item["type"] == "Microsoft.App/containerApps")
        self.assertEqual(app["properties"]["template"]["scale"]["minReplicas"], 0)
        self.assertEqual(app["properties"]["template"]["scale"]["maxReplicas"], 1)
        self.assertFalse(app["properties"]["configuration"]["ingress"]["allowInsecure"])
        env = app["properties"]["template"]["containers"][0]["env"]
        self.assertEqual({item["name"] for item in env}, {
            "API_BASE_URL", "UI_AUTH_CLIENT_ID", "API_AUTH_CLIENT_ID", "API_AUTH_TENANT_ID",
        })
        self.assertEqual(ui["parameters"]["uiAuthClientId"]["minLength"], 36)
        roles = [item for item in ui["resources"] if item["type"] == "Microsoft.Authorization/roleAssignments"]
        self.assertEqual(len(roles), 1)
        self.assertIn("registryName", roles[0]["scope"])
        self.assertIn("7f951dda-4ed3-4680-a7ca-43fe172d538d", ui["variables"]["pullRole"])

    def test_feedback_is_private_and_writer_is_container_scoped(self):
        module = next(
            item for item in self.template["resources"]
            if item["type"] == "Microsoft.Resources/deployments" and item["name"] == "storage"
        )
        storage = module["properties"]["template"]
        feedback = next(
            item for item in storage["resources"]
            if item["type"] == "Microsoft.Storage/storageAccounts/blobServices/containers"
            and "feedback" in item["name"]
        )
        self.assertEqual(feedback["properties"]["publicAccess"], "None")
        role = next(
            item for item in storage["resources"] if item["type"] == "Microsoft.Authorization/roleAssignments"
        )
        self.assertIn("feedback", role["scope"])
        self.assertNotIn("corpus", role["scope"])


if __name__ == "__main__":
    unittest.main()
