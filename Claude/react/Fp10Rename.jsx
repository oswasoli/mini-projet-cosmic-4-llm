import { useState } from "react";
import { api, errorText } from "./api";

export default function RenameConversation({ conversation }) {
  const [title, setTitle] = useState(conversation.title);
  const [message, setMessage] = useState("");

  const rename = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.patch(`/conversations/${conversation.id}`, { title });
      setMessage(`${data.message}: ${data.title}`);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={rename}>
      <input value={title} onChange={(e) => setTitle(e.target.value)} aria-label="title" />
      <button type="submit">Rename</button>
      <p role="status">{message}</p>
    </form>
  );
}
