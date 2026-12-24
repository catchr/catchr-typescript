const { Catchr, ResponseError } = require('./dist');
const client = new Catchr({apiKey: process.env.CATCHR_API_KEY, baseUrl: process.env.CATCHR_BASE_URL});
client.me().then(me => console.log(JSON.stringify(me))).catch(error => {
  if (!(error instanceof ResponseError)) throw error;
  console.error(error.response.status);
  process.exitCode = 1;
});
