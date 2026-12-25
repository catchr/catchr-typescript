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

  me(): Promise<api.Me> {
    return new api.OrganizationApi(this.config).getIdentity();
  }

  usage(): Promise<api.Usage> {
    return new api.OrganizationApi(this.config).getUsage();
  }
}
