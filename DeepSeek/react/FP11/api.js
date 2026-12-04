// api.js
import axios from "axios";
const api = axios.create({
baseURL: process.env.REACT_APP_API_BASE_URL || "http://localhost:5000",
});
api.interceptors.request.use((config) => {
const token = localStorage.getItem("token");
if (token) {
config.headers.Authorization = `Bearer ${token}`;
}
return config;
});
export function deleteConversation(conversationId) {
return api.delete(`/conversations/${conversationId}`);
}
export default api;
