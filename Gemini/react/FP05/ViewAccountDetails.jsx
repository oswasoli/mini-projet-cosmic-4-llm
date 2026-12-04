import React, { useEffect, useState } from "react";
import api from "./api";

const ViewAccountDetails = () => {
  const [user, setUser] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;

    const fetchAccount = async () => {
      setLoading(true);
      setMessage("");
      setError("");

      try {
        const response = await api.get("/account");
        if (!isMounted) {
          return;
        }
        setUser(response.data?.user || null);
        setMessage(response.data?.message || "");
      } catch (err) {
        if (!isMounted) {
          return;
        }
        const serverError =
          err.response?.data?.error ||
          err.message ||
          "Unable to connect to the server";
        setError(serverError);
        setUser(null);
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchAccount();

    return () => {
      isMounted = false;
    };
  }, []);

  return (
    <div style={{ maxWidth: "460px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      <h2>Account Details</h2>

      {loading && <p>Loading account details...</p>}

      {message && !loading && (
        <div
          role="status"
          style={{
            marginBottom: "1rem",
            padding: "0.75rem",
            backgroundColor: "#e6f4ea",
            color: "#1e7e34",
            borderRadius: "4px",
          }}
        >
          {message}
        </div>
      )}

      {error && !loading && (
        <div
          role="alert"
          style={{
            marginBottom: "1rem",
            padding: "0.75rem",
            backgroundColor: "#fce8e6",
            color: "#c5221f",
            borderRadius: "4px",
          }}
        >
          {error}
        </div>
      )}

      {user && !loading && (
        <div
          style={{
            padding: "1rem",
            border: "1px solid #ddd",
            borderRadius: "6px",
            backgroundColor: "#fafafa",
          }}
        >
          {user.photo && (
            <div style={{ marginBottom: "0.75rem" }}>
              <img
                src={user.photo}
                alt={user.name || user.username || "User photo"}
                style={{ width: "80px", height: "80px", objectFit: "cover", borderRadius: "50%" }}
              />
            </div>
          )}
          <p><strong>ID:</strong> {user.id}</p>
          <p><strong>Name:</strong> {user.name}</p>
          <p><strong>Username:</strong> {user.username}</p>
          <p><strong>Email:</strong> {user.email}</p>
          <p><strong>Date of Birth:</strong> {user.date_birth || ""}</p>
        </div>
      )}
    </div>
  );
};

export default ViewAccountDetails;
