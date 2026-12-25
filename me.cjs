const { Catchr, ResponseError, UsageToJSON } = require('./dist');
const client = new Catchr({apiKey: process.env.CATCHR_API_KEY, baseUrl: process.env.CATCHR_BASE_URL});
const sdk = require('./dist');
const requests = {
        me: () => client.me(),
        usage: () => client.usage().then(UsageToJSON),
        listConnectors: () => client.listConnectors({"category": "ads", "capability": "source"}).then(sdk.ConnectorListToJSON),
        getConnector: () => client.getConnector({"platform": "facebook-ads"}).then(sdk.ConnectorToJSON),
        listConnectorActions: () => client.listConnectorActions({"platform": "facebook-ads"}).then(sdk.ConnectorActionsToJSON),
        getConnectorAction: () => client.getConnectorAction({"platform": "facebook-ads", "id": "unknown"}).then(sdk.ConnectorActionToJSON),
        getConnectorDestination: () => client.getConnectorDestination({"platform": "big-query"}).then(sdk.ConnectorDestinationToJSON),
        listConnectorFields: () => client.listConnectorFields({"platform": "amazon-ads", "kind": "metric", "limit": 2, "options": {"report": "SPONSORED_PRODUCTS"}}).then(sdk.ConnectorFieldsToJSON),
        getConnectorField: () => client.getConnectorField({"platform": "shopify", "id": "customer/city"}).then(sdk.ConnectorFieldDetailToJSON),
        sourceFields: () => client.listConnectorFields({"platform": "shopify", "sourceId": "123", "accountId": "456"}).then(sdk.ConnectorFieldsToJSON),
        sourceField: () => client.getConnectorField({"platform": "shopify", "sourceId": "123", "accountId": "456", "id": "clicks"}).then(sdk.ConnectorFieldDetailToJSON),
        fieldOptions: () => client.listConnectorFields({platform: "facebook-ads", options: {"attribution_window": ["1d_click", "1d_view"], "use_account_attribution_setting": false}}).then(sdk.ConnectorFieldsToJSON),
        integerOption: () => client.listConnectorFields({platform: "ahrefs", options: {result_limit: 100}}).then(sdk.ConnectorFieldsToJSON),
};
const request = requests[process.argv[2] || 'me']();
request.then(result => console.log(JSON.stringify(result))).catch(error => {
  if (!(error instanceof ResponseError)) throw error;
  console.error(error.response.status);
  process.exitCode = 1;
});
