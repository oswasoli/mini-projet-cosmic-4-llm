import { useState } from "react";
import { api, errorText } from "./api";

export default function ShareConversation({ conversationId }) {
  const [link, setLink] = useState("");
  const [message, setMessage] = useState("");

  const share = async () => {
    try {
      const { data } = await api.post(`/conversations/${conversationId}/share`);
      setLink(data.link);
      setMessage(data.message);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <div>
      <button type="button" onClick={share}>Share</button>
      {link && <a href={link}>{link}</a>}
      <p role="status">{message}</p>
    </div>
  );
}
