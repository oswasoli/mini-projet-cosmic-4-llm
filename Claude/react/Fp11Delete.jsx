import { useState } from "react";
import { api, errorText } from "./api";

export default function DeleteConversation({ conversation, onDeleted }) {
  const [message, setMessage] = useState("");

  const remove = async () => {
    if (!window.confirm(`Delete "${conversation.title}"?`)) {
      return;
    }
    try {
      const { data } = await api.delete(`/conversations/${conversation.id}`);
      setMessage(data.message);
      onDeleted?.(conversation.id);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <div>
      <button type="button" onClick={remove}>Delete conversation</button>
      <p role="status">{message}</p>
    </div>
  );
}
