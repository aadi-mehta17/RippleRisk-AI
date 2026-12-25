import {rippleClient} from "./rippleClient.mjs";
import assert from "node:assert/strict";
const api = rippleClient(process.env.RIPPLERISK_API_TOKEN);
const {items} = await api.stocks({simulation_only:true, limit:3});
assert.equal(items.length,3);
const holdings=Object.fromEntries(items.map(stock=>[stock.isin,10000]));
assert.equal((await api.explanation(items[0].isin)).isin,items[0].isin);
assert.ok((await api.coverage()));
for (const venue of ["NSE","BSE"]) {
  assert.equal((await api.screen({venue,limit:3})).items.length,3);
}
assert.ok((await api.news()).items.length);
assert.equal((await api.research()).symbols,218);
assert.equal((await api.compare(holdings,.5)).evaluation_year,2025);
assert.equal(await (await api.pdf(holdings,.5)).slice(0,5).text(),"%PDF-");
await assert.rejects(api.compare(holdings,.1),{status:422});
console.log("Client verification passed");
