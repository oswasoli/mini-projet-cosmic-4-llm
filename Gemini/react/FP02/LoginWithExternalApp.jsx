import React, { useState } from "react";
import api from "./api";

const LoginWithExternalApp = ({ getExternalToken, onLoginSuccess }) => {
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [userName, setUserName] = useState("");
  const [loading, setLoading] = useState(false);

  const handleExternalLogin = async () => {
    setMessage("");
    setError("");
    setUserName("");
    setLoading(true);

    try {
      if (typeof getExternalToken !== "function") {
        setError("External token provider is not configured");
        return;
      }

      const externalToken = await getExternalToken();
      if (!externalToken) {
        setError("Refused external authentication");
        return;
      }

      const response = await api.post("/auth/external/login", {
        external_token: externalToken,
      });

      const { token, user, message: serverMessage } = response.data;

      if (token) {
        localStorage.setItem("authToken", token);
      }

      setUserName(user?.name || user?.username || "");
      setMessage(serverMessage || "Login successful");

      if (typeof onLoginSuccess === "function") {
        onLoginSuccess({ token, user });
      }
    } catch (err) {
      const serverError =
        err.response?.data?.error ||
        err.message ||
        "Unable to connect to the server";
      setError(serverError);
      setUserName("");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: "400px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      <h2>Login with External App</h2>

      <button
        type="button"
        onClick={handleExternalLogin}
        disabled={loading}
        style={{ width: "100%", padding: "0.6rem", cursor: "pointer" }}
      >
        {loading ? "Authenticating..." : "Continue with External App"}
      </button>

      {message && (
        <div
          role="status"
          style={{
            marginTop: "1rem",
            padding: "0.75rem",
            backgroundColor: "#e6f4ea",
            color: "#1e7e34",
            borderRadius: "4px",
          }}
        >
          {message}
        </div>
      )}

      {userName && (
        <div
          style={{
            marginTop: "0.75rem",
            padding: "0.75rem",
            backgroundColor: "#f1f3f4",
            borderRadius: "4px",
          }}
        >
          <strong>User:</strong> {userName}
        </div>
      )}

      {error && (
        <div
          role="alert"
          style={{
            marginTop: "1rem",
            padding: "0.75rem",
            backgroundColor: "#fce8e6",
            color: "#c5221f",
            borderRadius: "4px",
          }}
        >
          {error}
        </div>
      )}
    </div>
  );
};

export default LoginWithExternalApp;
