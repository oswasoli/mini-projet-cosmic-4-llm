import { useEffect, useState } from "react";
import { api, errorText } from "./api";

export default function ViewAccount() {
  const [user, setUser] = useState(null);
  const [message, setMessage] = useState("");

  useEffect(() => {
    api.get("/account")
      .then(({ data }) => setUser(data.user))
      .catch((error) => setMessage(errorText(error)));
  }, []);

  if (!user) {
    return <p role="status">{message || "Loading..."}</p>;
  }
  return (
    <dl>
      <dt>Name</dt><dd>{user.name}</dd>
      <dt>Username</dt><dd>{user.username}</dd>
      <dt>Email</dt><dd>{user.email}</dd>
      <dt>Date of birth</dt><dd>{user.date_birth}</dd>
      <dd><img src={user.photo} alt={user.name} width="96" /></dd>
    </dl>
  );
}
