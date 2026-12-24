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

  me(): Promise<api.Me> {
    return new api.OrganizationApi(this.config).getIdentity();
  }

  usage(): Promise<api.Usage> {
    return new api.OrganizationApi(this.config).getUsage();
  }
}
