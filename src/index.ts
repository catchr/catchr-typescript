import * as api from './generated';

export { ResponseError } from './generated';
export * from './generated/models';

export class Catchr {
  private readonly config: api.Configuration;

  constructor({ apiKey, baseUrl = 'https://api.catchr.io/v1' }: { apiKey: string; baseUrl?: string }) {
    this.config = new api.Configuration({
      basePath: baseUrl.replace(/\/$/, ''),
      accessToken: apiKey,
      fetchApi: (url, init) => fetch(url, { ...init, redirect: 'error', signal: AbortSignal.timeout(30000) }),
    });
  }

  query(body: api.Query & { format: 'csv' }): Promise<string>;
  query(body: api.Query & { format?: 'json' }): Promise<Array<Record<string, unknown>>>;
  query(body: api.Query): Promise<Array<Record<string, unknown>> | string>;
  async query(body: api.Query): Promise<Array<Record<string, unknown>> | string> {
    const response = await new api.AnalyticsApi(this.config).runQueryRaw({ query: body });
    if (body.format === 'csv') return response.raw.text();
    return new api.JSONApiResponse<Array<Record<string, unknown>>>(response.raw).value();
  }

  unifiedQuery(body: api.UnifiedQuery & { format: 'csv' }): Promise<string>;
  unifiedQuery(body: api.UnifiedQuery & { format?: 'json' }): Promise<Array<Record<string, unknown>>>;
  unifiedQuery(body: api.UnifiedQuery): Promise<Array<Record<string, unknown>> | string>;
  async unifiedQuery(body: api.UnifiedQuery): Promise<Array<Record<string, unknown>> | string> {
    const response = await new api.AnalyticsApi(this.config).runUnifiedQueryRaw({ unifiedQuery: body });
    if (body.format === 'csv') return response.raw.text();
    return new api.JSONApiResponse<Array<Record<string, unknown>>>(response.raw).value();
  }

  unifiedFields(body: api.UnifiedFields): Promise<api.UnifiedFieldList> {
    return new api.AnalyticsApi(this.config).listUnifiedFields({ unifiedFields: body });
  }

  listAccounts(params: api.ListAccountsRequest = {}): Promise<api.AccountList> {
    return new api.AccountsApi(this.config).listAccounts(params);
  }

  getAccount(params: api.GetAccountRequest): Promise<api.Account> {
    return new api.AccountsApi(this.config).getAccount(params);
  }

  listConnectors(params: api.ListConnectorsRequest = {}): Promise<api.ConnectorList> {
    return new api.ConnectorsApi(this.config).listConnectors(params);
  }

  getConnector(params: api.GetConnectorRequest): Promise<api.Connector> {
    return new api.ConnectorsApi(this.config).getConnector(params);
  }

  listConnectorActions(params: api.ListConnectorActionsRequest): Promise<api.ConnectorActions> {
    return new api.ConnectorsApi(this.config).listConnectorActions(params);
  }

  getConnectorAction(params: api.GetConnectorActionRequest): Promise<api.ConnectorAction> {
    return new api.ConnectorsApi(this.config).getConnectorAction(params);
  }

  getConnectorDestination(params: api.GetConnectorDestinationRequest): Promise<api.ConnectorDestination> {
    return new api.ConnectorsApi(this.config).getConnectorDestination(params);
  }

  listConnectorFields(params: api.ListConnectorFieldsRequest): Promise<api.ConnectorFields> {
    return new api.ConnectorsApi(this.config).listConnectorFields(params);
  }

  getConnectorField(params: api.GetConnectorFieldRequest): Promise<api.ConnectorFieldDetail> {
    return new api.ConnectorsApi(this.config).getConnectorField(params);
  }

  listDestinations(params: api.ListDestinationsRequest = {}): Promise<api.DestinationList> {
    return new api.DestinationsApi(this.config).listDestinations(params);
  }

  getDestination(params: api.GetDestinationRequest): Promise<api.Destination> {
    return new api.DestinationsApi(this.config).getDestination(params);
  }

  me(): Promise<api.Me> {
    return new api.OrganizationApi(this.config).getIdentity();
  }

  usage(): Promise<api.Usage> {
    return new api.OrganizationApi(this.config).getUsage();
  }

  listSources(params: api.ListSourcesRequest = {}): Promise<api.SourceList> {
    return new api.SourcesApi(this.config).listSources(params);
  }

  getSource(params: api.GetSourceRequest): Promise<api.Source> {
    return new api.SourcesApi(this.config).getSource(params);
  }

  listSourceAccounts(params: api.ListSourceAccountsRequest): Promise<api.AccountList> {
    return new api.SourcesApi(this.config).listSourceAccounts(params);
  }
}
