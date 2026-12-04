import axios from "axios";
const client = axios.create({
baseURL: "/api",
});
client.interceptors.request.use((config) => {
const token = localStorage.getItem("token");
if (token) {
config.headers.Authorization = `Bearer ${token}`;
}
return config;
});
export function postConversationMessage(conversationId, payload) {
return client.post(`/conversations/${conversationId}/messages`, payload);
}
export default client;
