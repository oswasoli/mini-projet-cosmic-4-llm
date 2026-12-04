import { useState } from "react";
import { api, errorText } from "./api";

export default function DeleteAccount() {
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");

  const remove = async (e) => {
    e.preventDefault();
    if (!window.confirm("Delete your account permanently?")) {
      return;
    }
    try {
      const { data } = await api.delete("/account", { data: { password } });
      sessionStorage.removeItem("token");
      setMessage(data.message);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={remove}>
      <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} aria-label="password" />
      <button type="submit">Delete account</button>
      <p role="status">{message}</p>
    </form>
  );
}
