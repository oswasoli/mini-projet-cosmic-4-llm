import { useState } from "react";
import { api, errorText } from "./api";

export default function LoginExternal({ getExternalToken }) {
  const [message, setMessage] = useState("");

  const login = async () => {
    try {
      const externalToken = await getExternalToken();
      const { data } = await api.post("/auth/external/login", { external_token: externalToken });
      sessionStorage.setItem("token", data.token);
      setMessage(`${data.message}: ${data.user.name}`);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <div>
      <button type="button" onClick={login}>Continue with external app</button>
      <p role="status">{message}</p>
    </div>
  );
}
