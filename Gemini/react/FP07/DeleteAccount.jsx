import React, { useState } from "react";
import api from "./api";

const DeleteAccount = ({ onAccountDeleted }) => {
  const [password, setPassword] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleDelete = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    if (!confirmed) {
      setError("Please confirm account deletion");
      return;
    }

    setLoading(true);

    try {
      const response = await api.delete("/account", {
        data: { password },
      });

      localStorage.removeItem("authToken");
      setPassword("");
      setConfirmed(false);
      setMessage(response.data?.message || "Account deleted successfully");

      if (typeof onAccountDeleted === "function") {
        onAccountDeleted();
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
      <h2>Delete Account</h2>

      <form onSubmit={handleDelete} noValidate>
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="password" style={{ display: "block", marginBottom: "0.25rem" }}>
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label style={{ display: "flex", alignItems: "center", gap: "0.5rem", cursor: "pointer" }}>
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
            />
            <span>I confirm that I want to permanently delete my account</span>
          </label>
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{
            width: "100%",
            padding: "0.6rem",
            backgroundColor: "#c5221f",
            color: "#ffffff",
            border: "none",
            borderRadius: "4px",
            cursor: "pointer",
          }}
        >
          {loading ? "Deleting..." : "Delete Account"}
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
          {message}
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

export default DeleteAccount;
