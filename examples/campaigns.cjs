const { Catchr, QueryFromJSON } = require('../dist');
const client = new Catchr({
  apiKey: process.env.CATCHR_API_KEY,
  baseUrl: process.env.CATCHR_BASE_URL,
});

client.analytics.query(QueryFromJSON(require('../query.json')))
  .then(rows => console.log(JSON.stringify(rows)))
  .catch(error => {
    console.error('Query failed', error.response?.status ?? error.name);
    process.exitCode = 1;
  });
