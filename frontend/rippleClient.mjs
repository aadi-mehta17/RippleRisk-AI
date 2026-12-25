/** Local browser client. Keep an optional API token in memory only. */
export function rippleClient(token = "") {
  async function request(path, { query = {}, body, signal } = {}) {
    const url = new URL("http://127.0.0.1:8000/api/" + path);
    for (const [key,value] of Object.entries(query))
      if (value != null && value !== "") url.searchParams.set(key, value);
    const headers = {};
    if (token) headers.Authorization = "Bearer " + token;
    if (body) headers["Content-Type"] = "application/json";
    const res = await fetch(url, {
      method: body ? "POST" : "GET", headers, signal, body: JSON.stringify(body)
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw Object.assign(new Error(typeof data.detail === "string" ? data.detail : "Request failed (" + res.status + ")"),
        {status: res.status, detail: data.detail});
    }
    return res.headers.get("content-type")?.includes("application/pdf") ? res.blob() : res.json();
  }
  return {
    coverage: () => request("data/coverage"),
    stocks: (query,signal) => request("stocks",{query,signal}),
    screen: (query,signal) => request("market/screener",{query,signal}),
    news: (query,signal) => request("market/news",{query,signal}),
    research: () => request("models/multi-sector"),
    explanation: isin => request("stocks/"+encodeURIComponent(isin)+"/explanation"),
    compare: (holdings,cap) => request("portfolio/analyze",{body:{holdings,cap}}),
    pdf: (holdings,cap) => request("reports/portfolio",{body:{holdings,cap}})
  };
}
