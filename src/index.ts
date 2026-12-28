import * as api from './generated';

export { ResponseError } from './generated';
export * from './generated/models';

export class Catchr {
  readonly analytics: Analytics;
  private readonly config: api.Configuration;

  constructor({ apiKey, baseUrl = 'https://api.catchr.io/v1' }: { apiKey: string; baseUrl?: string }) {
    this.config = new api.Configuration({
      basePath: baseUrl.replace(/\/$/, ''),
      accessToken: apiKey,
      fetchApi: (url, init) => fetch(url, { ...init, redirect: 'error', signal: AbortSignal.timeout(30000) }),
    });
    this.analytics = new Analytics(this.config, apiKey);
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

  createAdsAd(body: api.ActionRequest, stage?: boolean): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).createAdsAd({actionRequest: body, stage});
  }

  updateAdsBudget(body: api.ActionRequest, stage?: boolean): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).updateAdsBudget({actionRequest: body, stage});
  }

  createAdsCampaign(body: api.ActionRequest, stage?: boolean): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).createAdsCampaign({actionRequest: body, stage});
  }

  enableAdsCampaign(body: api.ActionRequest, stage?: boolean): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).enableAdsCampaign({actionRequest: body, stage});
  }

  getAdsCampaign(body: api.ActionRequest): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).getAdsCampaign({actionRequest: body});
  }

  listAdsCampaigns(body: api.ActionRequest): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).listAdsCampaigns({actionRequest: body});
  }

  pauseAdsCampaign(body: api.ActionRequest, stage?: boolean): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).pauseAdsCampaign({actionRequest: body, stage});
  }

  updateAdsCampaign(body: api.ActionRequest, stage?: boolean): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).updateAdsCampaign({actionRequest: body, stage});
  }

  confirmAction(body: api.ActionStageReference): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).confirmAction({actionStageReference: body});
  }

  getActionStatus(body: api.ActionStageReference): Promise<api.ActionResponse> {
    return new api.ActionsApi(this.config).getActionStatus({actionStageReference: body});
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

export type FieldJson = Record<string, unknown>;
type Send = (method: string, path: string, body?: FieldJson, headers?: Record<string, string>, params?: Record<string, string | number>) => Promise<FieldJson | null>;

class Analytics {
  readonly customFields: CustomFields;

  constructor(private config: api.Configuration, key: string) {
    this.customFields = new CustomFields(async (method, path, body, headers, params) => {
      const url = new URL(config.basePath + path);
      for (const [k,v] of Object.entries(params || {})) url.searchParams.set(k, String(v));
      const response = await fetch(url, {
        method, redirect: 'error', signal: AbortSignal.timeout(30000),
        headers: { Authorization: 'Bearer ' + key, 'Content-Type': 'application/json', ...headers },
        body: JSON.stringify(body),
      });
      if (!response.ok) throw new api.ResponseError(response);
      return response.status === 204 ? null : response.json();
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


}

class CustomFields {
  readonly expressions: Expressions;
  readonly functions: Functions;
  constructor(private send: Send) {
    this.expressions = new Expressions(send);
    this.functions = new Functions(send);
  }
  async list(params: Record<string, string | number> = {}): Promise<FieldJson | null> {
    return this.send('GET', `/analytics/custom-fields`, undefined, undefined, params);
  }

  async create(body: FieldJson, idempotency_key: string): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields`, body, {'Idempotency-Key': idempotency_key}, undefined);
  }

  async get(id: string): Promise<FieldJson | null> {
    return this.send('GET', `/analytics/custom-fields/${encodeURIComponent(id)}`, undefined, undefined, undefined);
  }

  async update(id: string, body: FieldJson): Promise<FieldJson | null> {
    return this.send('PUT', `/analytics/custom-fields/${encodeURIComponent(id)}`, body, undefined, undefined);
  }

  async delete(id: string, if_match: string): Promise<FieldJson | null> {
    return this.send('DELETE', `/analytics/custom-fields/${encodeURIComponent(id)}`, undefined, {'If-Match': if_match}, undefined);
  }

  async archive(id: string, body: FieldJson): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields/${encodeURIComponent(id)}/archive`, body, undefined, undefined);
  }

  async dependencies(id: string): Promise<FieldJson | null> {
    return this.send('GET', `/analytics/custom-fields/${encodeURIComponent(id)}/dependencies`, undefined, undefined, undefined);
  }

  async unarchive(id: string, body: FieldJson): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields/${encodeURIComponent(id)}/unarchive`, body, undefined, undefined);
  }
}

class Expressions {
  constructor(private send: Send) {}
  async format(body: FieldJson): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields/expressions/format`, body, undefined, undefined);
  }

  async parse(body: FieldJson): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields/expressions/parse`, body, undefined, undefined);
  }

  async preview(body: FieldJson): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields/expressions/preview`, body, undefined, undefined);
  }

  async validate(body: FieldJson): Promise<FieldJson | null> {
    return this.send('POST', `/analytics/custom-fields/expressions/validate`, body, undefined, undefined);
  }
}

class Functions {
  constructor(private send: Send) {}
  async list(): Promise<FieldJson | null> {
    return this.send('GET', `/analytics/custom-fields/functions`, undefined, undefined, undefined);
  }
}
