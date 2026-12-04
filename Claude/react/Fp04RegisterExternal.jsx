import { useState } from "react";
import { api, errorText, readFile } from "./api";

export default function RegisterExternal({ getExternalToken }) {
  const [dateBirth, setDateBirth] = useState("");
  const [photo, setPhoto] = useState("");
  const [message, setMessage] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    try {
      const externalToken = await getExternalToken();
      const { data } = await api.post("/auth/external/register",
        { external_token: externalToken, date_birth: dateBirth, photo });
      setMessage(`${data.message}: ${data.user.email}`);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      <input type="date" value={dateBirth} onChange={(e) => setDateBirth(e.target.value)} aria-label="date_birth" />
      <input type="file" accept="image/png,image/jpeg" aria-label="photo"
        onChange={async (e) => setPhoto(await readFile(e.target.files[0]))} />
      <button type="submit">Register with external app</button>
      <p role="status">{message}</p>
    </form>
  );
}
