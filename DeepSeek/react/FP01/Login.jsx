import { useState } from "react";
import api, { setAuthToken } from "./api";

const TOKEN_KEY = "auth_token";

function Login() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState(null); // { type: "error" | "success", text: string }
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (event) => {
    event.preventDefault();
    setMessage(null);
    setLoading(true);

    try {
      const response = await api.post("/auth/login", { email, password });
      const { token, user } = response.data;

      localStorage.setItem(TOKEN_KEY, token);
      setAuthToken(token);

      setMessage({
        type: "success",
        text: `Bienvenue ${user.name || user.username || user.email}`,
      });
      setPassword("");
    } catch (error) {
      const serverMessage =
        error.response?.data?.message || "Une erreur inattendue est survenue.";
      setMessage({ type: "error", text: serverMessage });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="login-container">
      <h1>Connexion</h1>
      <form onSubmit={handleSubmit} noValidate>
        <div className="form-field">
          <label htmlFor="email">Email</label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            autoComplete="email"
            disabled={loading}
            required
          />
        </div>

        <div className="form-field">
          <label htmlFor="password">Mot de passe</label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            autoComplete="current-password"
            disabled={loading}
            required
          />
        </div>

        <button type="submit" disabled={loading}>
          {loading ? "Connexion..." : "Se connecter"}
        </button>
      </form>

      {message && (
        <p
          role="alert"
          className={message.type === "error" ? "message error" : "message success"}
        >
          {message.text}
        </p>
      )}
    </div>
  );
}

export default Login;
