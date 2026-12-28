const { Catchr, ResponseError, UsageToJSON } = require('./dist');
const client = new Catchr({apiKey: process.env.CATCHR_API_KEY, baseUrl: process.env.CATCHR_BASE_URL});
const sdk = require('./dist');
const requests = {
        me: () => client.me(),
        usage: () => client.usage().then(UsageToJSON),
        listAccounts: () => client.listAccounts({"scope": "available", "platform": "facebook-ads"}).then(sdk.AccountListToJSON),
        getAccount: () => client.getAccount({"platform": "facebook-ads", "id": "act_111"}).then(sdk.AccountToJSON),
        query_json: () => client.query({"platform": "facebook-ads", "accounts": [{"id": "act_111", "sourceId": "1"}], "date": "LAST_7_DAYS", "fields": ["campaign_name", "clicks"], "filters": [{"field": "clicks", "type": "greater_than", "value": 0}], "format": "json"}),
        query_csv: () => client.query({"platform": "facebook-ads", "accounts": [{"id": "act_111", "sourceId": "1"}], "date": "LAST_7_DAYS", "fields": ["campaign_name", "clicks"], "filters": [{"field": "clicks", "type": "greater_than", "value": 0}], "format": "csv"}),
        unified_fields: () => client.unifiedFields({"accounts": [{"id": "1234567890", "sourceId": "2"}, {"id": "act_111", "sourceId": "1"}]}).then(sdk.UnifiedFieldListToJSON),
        unified_query_json: () => client.unifiedQuery({"accounts": [{"id": "1234567890", "sourceId": "2"}, {"id": "act_111", "sourceId": "1"}], "date": "LAST_7_DAYS", "fields": ["cost_per_click"], "format": "json"}),
        unified_query_csv: () => client.unifiedQuery({"accounts": [{"id": "1234567890", "sourceId": "2"}, {"id": "act_111", "sourceId": "1"}], "date": "LAST_7_DAYS", "fields": ["cost_per_click"], "format": "csv"}),
        listConnectors: () => client.listConnectors({"category": "ads", "capability": "source"}).then(sdk.ConnectorListToJSON),
        getConnector: () => client.getConnector({"platform": "facebook-ads"}).then(sdk.ConnectorToJSON),
        listConnectorActions: () => client.listConnectorActions({"platform": "facebook-ads"}).then(sdk.ConnectorActionsToJSON),
        getConnectorAction: () => client.getConnectorAction({"platform": "facebook-ads", "id": "unknown"}).then(sdk.ConnectorActionToJSON),
        getConnectorDestination: () => client.getConnectorDestination({"platform": "big-query"}).then(sdk.ConnectorDestinationToJSON),
        listConnectorFields: () => client.listConnectorFields({"platform": "amazon-ads", "kind": "metric", "limit": 2, "options": {"report": "SPONSORED_PRODUCTS"}}).then(sdk.ConnectorFieldsToJSON),
        getConnectorField: () => client.getConnectorField({"platform": "shopify", "id": "customer/city"}).then(sdk.ConnectorFieldDetailToJSON),
        listDestinations: () => client.listDestinations({"platform": "big-query"}).then(sdk.DestinationListToJSON),
        getDestination: () => client.getDestination({"id": "1"}).then(sdk.DestinationToJSON),
        listSources: () => client.listSources({"include": "accounts"}).then(sdk.SourceListToJSON),
        getSource: () => client.getSource({"id": "1", "include": "accounts"}).then(sdk.SourceToJSON),
        listSourceAccounts: () => client.listSourceAccounts({"id": "1", "scope": "inactive"}).then(sdk.AccountListToJSON),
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
