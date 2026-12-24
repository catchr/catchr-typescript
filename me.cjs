const { Catchr, ResponseError, UsageToJSON } = require('./dist');
const client = new Catchr({apiKey: process.env.CATCHR_API_KEY, baseUrl: process.env.CATCHR_BASE_URL});
const request = process.argv[2] === 'usage' ? client.usage().then(UsageToJSON) : client.me();
request.then(result => console.log(JSON.stringify(result))).catch(error => {
  if (!(error instanceof ResponseError)) throw error;
  console.error(error.response.status);
  process.exitCode = 1;
});
