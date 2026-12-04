import { useState } from "react";
import { api, errorText } from "./api";

export default function RegenerateResponse({ conversationId, messageId }) {
  const [reply, setReply] = useState(null);
  const [message, setMessage] = useState("");

  const regenerate = async () => {
    try {
      const { data } = await api.post(
        `/conversations/${conversationId}/messages/${messageId}/regenerate`);
      setReply(data.reply);
      setMessage(data.message);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <div>
      <button type="button" onClick={regenerate}>Regenerate</button>
      {reply && <p>{reply.message.content.parts.join("\n")}</p>}
      <p role="status">{message}</p>
    </div>
  );
}
