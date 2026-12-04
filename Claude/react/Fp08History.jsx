import { useEffect, useState } from "react";
import { api, errorText } from "./api";

export default function ConversationHistory() {
  const [conversations, setConversations] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.get("/conversations")
      .then(({ data }) => {
        setConversations(data.conversations);
        setMessage(data.message ?? "");
      })
      .catch((error) => setMessage(errorText(error)));
  }, []);

  return (
    <nav>
      <ul>
        {conversations.map((item) => (
          <li key={item.id}>{item.title} <time>{item.updated_at}</time></li>
        ))}
      </ul>
      <p role="status">{message}</p>
    </nav>
  );
}
