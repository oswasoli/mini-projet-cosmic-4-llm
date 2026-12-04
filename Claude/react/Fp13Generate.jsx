import { useState } from "react";
import { api, errorText } from "./api";

export default function GenerateResponse({ conversationId, parent }) {
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);
  const [reply, setReply] = useState(null);
  const [message, setMessage] = useState("");

  const send = async (e) => {
    e.preventDefault();
    try {
      const attachment = file ? { name: file.name, content: await file.text() } : null;
      const { data } = await api.post(`/conversations/${conversationId}/messages`,
        { text, file: attachment, parent });
      setReply(data.reply);
      setMessage(data.message);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={send}>
      <textarea value={text} onChange={(e) => setText(e.target.value)} aria-label="prompt" />
      <input type="file" accept=".txt,.md,.csv" onChange={(e) => setFile(e.target.files[0])} aria-label="file" />
      <button type="submit">Send</button>
      {reply && <p>{reply.message.content.parts.join("\n")}</p>}
      <p role="status">{message}</p>
    </form>
  );
}
