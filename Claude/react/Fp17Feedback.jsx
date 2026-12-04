import { useState } from "react";
import { api, errorText } from "./api";

export default function AddFeedback({ conversationId, messageId }) {
  const [message, setMessage] = useState("");

  const rate = async (rating) => {
    try {
      const { data } = await api.post(
        `/conversations/${conversationId}/messages/${messageId}/feedback`, { rating });
      setMessage(`${data.message}: ${data.rating}`);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <div>
      <button type="button" onClick={() => rate("like")}>Like</button>
      <button type="button" onClick={() => rate("dislike")}>Dislike</button>
      <p role="status">{message}</p>
    </div>
  );
}
