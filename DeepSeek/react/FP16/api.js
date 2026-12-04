// api.js
import axios from "axios";
const api = axios.create({
baseURL: process.env.REACT_APP_API_URL || "",
headers: { "Content-Type": "application/json" },
timeout: 15000,
});
export function getSharedConversation(acronym) {
return api.get(`/shared/${encodeURIComponent(acronym)}`);
}
export default api;
