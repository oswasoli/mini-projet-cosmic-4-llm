// api.js
import axios from "axios";
const api = axios.create({
baseURL: process.env.REACT_APP_API_URL || "http://localhost:5000",
headers: { "Content-Type": "application/json" },
});
export async function externalLogin(externalToken) {
const response = await api.post("/auth/external/login", {
external_token: externalToken,
});
return response.data;
}
export default api;
