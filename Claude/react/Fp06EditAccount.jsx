import { useState } from "react";
import { api, errorText, readFile } from "./api";

const FIELDS = [["name", "text"], ["username", "text"], ["email", "email"],
  ["password", "password"], ["confirm_password", "password"], ["date_birth", "date"]];

export default function EditAccount({ user }) {
  const [form, setForm] = useState({ ...user, password: "", confirm_password: "" });
  const [message, setMessage] = useState("");
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const pickPhoto = async (e) => {
    const photo = await readFile(e.target.files[0]);
    setForm((current) => ({ ...current, photo }));
  };

  const submit = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.put("/account", form);
      setMessage(`${data.message}: ${data.user.email}`);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      {FIELDS.map(([field, type]) => (
        <input key={field} name={field} type={type} placeholder={field}
          value={form[field] ?? ""} onChange={change} />
      ))}
      <input type="file" accept="image/png,image/jpeg" onChange={pickPhoto} aria-label="photo" />
      <button type="submit">Save</button>
      <p role="status">{message}</p>
    </form>
  );
}
