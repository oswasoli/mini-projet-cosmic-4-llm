import { useState } from "react";
import { api, errorText } from "./api";

export default function CreateConversation({ onCreated }) {
  const [title, setTitle] = useState("");
  const [message, setMessage] = useState("");

  const create = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/conversations", { title });
      setMessage(`${data.message}: ${data.conversation.title}`);
      onCreated?.(data.conversation);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={create}>
      <input value={title} onChange={(e) => setTitle(e.target.value)} aria-label="title" />
      <button type="submit">New conversation</button>
      <p role="status">{message}</p>
    </form>
  );
}
