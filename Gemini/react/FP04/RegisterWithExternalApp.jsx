import React, { useState } from "react";
import api from "./api";

const RegisterWithExternalApp = ({ getExternalToken, onRegisterSuccess }) => {
  const [dateBirth, setDateBirth] = useState("");
  const [photoFile, setPhotoFile] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setUser(null);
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

      const formData = new FormData();
      formData.append("external_token", externalToken);
      formData.append("date_birth", dateBirth);
      if (photoFile) {
        formData.append("photo", photoFile);
      }

      const response = await api.post("/auth/external/register", formData);
      const { token, user: registeredUser, message: serverMessage } = response.data;

      if (token) {
        localStorage.setItem("authToken", token);
      }

      setUser(registeredUser || null);
      setMessage(serverMessage || "External registration successful");

      if (typeof onRegisterSuccess === "function") {
        onRegisterSuccess({ token, user: registeredUser });
      }
    } catch (err) {
      const serverError =
        err.response?.data?.error ||
        err.message ||
        "Unable to connect to the server";
      setError(serverError);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: "420px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      <h2>Register with External App</h2>

      <form onSubmit={handleSubmit} noValidate>
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="dateBirth" style={{ display: "block", marginBottom: "0.25rem" }}>
            Date of Birth
          </label>
          <input
            id="dateBirth"
            type="date"
            value={dateBirth}
            onChange={(e) => setDateBirth(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label htmlFor="photo" style={{ display: "block", marginBottom: "0.25rem" }}>
            Photo (PNG or JPEG, max 2 MB)
          </label>
          <input
            id="photo"
            type="file"
            accept=".png,.jpg,.jpeg,image/png,image/jpeg"
            onChange={(e) => setPhotoFile(e.target.files?.[0] || null)}
            style={{ width: "100%", padding: "0.4rem", boxSizing: "border-box" }}
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{ width: "100%", padding: "0.6rem", cursor: "pointer" }}
        >
          {loading ? "Registering..." : "Register with External App"}
        </button>
      </form>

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
          <div>{message}</div>
          {user && (
            <div style={{ marginTop: "0.25rem" }}>
              <strong>User:</strong> {user.name || user.username} ({user.email})
            </div>
          )}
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

export default RegisterWithExternalApp;
