import { useEffect, useState } from "react";
import { api, errorText } from "./api";

export default function Conversation({ id }) {
  const [conversation, setConversation] = useState(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.get(`/conversations/${id}`)
      .then(({ data }) => setConversation(data.conversation))
      .catch((error) => setMessage(errorText(error)));
  }, [id]);

  if (!conversation) {
    return <p role="status">{message || "Loading..."}</p>;
  }
  return (
    <article>
      <h2>{conversation.title}</h2>
      {Object.values(conversation.mapping).map((node) => (
        <p key={node.id}>
          <strong>{node.message.author.role}</strong>: {node.message.content.parts.join("\n")}
        </p>
      ))}
    </article>
  );
}
