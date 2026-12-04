import React, { useEffect, useState } from "react";
import api from "./api";

const formatDateInput = (rawDate) => {
  if (!rawDate) {
    return "";
  }
  const str = String(rawDate);
  return str.includes("T") ? str.split("T")[0] : str.slice(0, 10);
};

const EditAccount = ({ user, onAccountUpdated }) => {
  const [name, setName] = useState(user?.name || "");
  const [username, setUsername] = useState(user?.username || "");
  const [email, setEmail] = useState(user?.email || "");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [dateBirth, setDateBirth] = useState(formatDateInput(user?.date_birth));
  const [photoFile, setPhotoFile] = useState(null);
  const [existingPhoto, setExistingPhoto] = useState(user?.photo || "");

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setName(user?.name || "");
    setUsername(user?.username || "");
    setEmail(user?.email || "");
    setPassword("");
    setConfirmPassword("");
    setDateBirth(formatDateInput(user?.date_birth));
    setExistingPhoto(user?.photo || "");
    setPhotoFile(null);
  }, [user]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setLoading(true);

    try {
      const formData = new FormData();
      formData.append("name", name);
      formData.append("username", username);
      formData.append("email", email);
      formData.append("password", password);
      formData.append("confirm_password", confirmPassword);
      formData.append("date_birth", dateBirth);

      if (photoFile) {
        formData.append("photo", photoFile);
      } else if (existingPhoto) {
        formData.append("photo", existingPhoto);
      }

      const response = await api.put("/account", formData);
      const { user: updatedUser, message: serverMessage } = response.data;

      setMessage(serverMessage || "Account updated successfully");
      setPassword("");
      setConfirmPassword("");
      setPhotoFile(null);
      if (updatedUser?.photo) {
        setExistingPhoto(updatedUser.photo);
      }

      if (typeof onAccountUpdated === "function") {
        onAccountUpdated(updatedUser);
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
      <h2>Edit Account</h2>

      <form onSubmit={handleSubmit} noValidate>
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="name" style={{ display: "block", marginBottom: "0.25rem" }}>
            Name
          </label>
          <input
            id="name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="username" style={{ display: "block", marginBottom: "0.25rem" }}>
            Username
          </label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="email" style={{ display: "block", marginBottom: "0.25rem" }}>
            Email
          </label>
          <input
            id="email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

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

        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="password" style={{ display: "block", marginBottom: "0.25rem" }}>
            Password
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="confirmPassword" style={{ display: "block", marginBottom: "0.25rem" }}>
            Confirm Password
          </label>
          <input
            id="confirmPassword"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label htmlFor="photo" style={{ display: "block", marginBottom: "0.25rem" }}>
            Photo (PNG or JPEG, max 2 MB)
          </label>
          {existingPhoto && !photoFile && (
            <div style={{ marginBottom: "0.4rem", fontSize: "0.85rem", color: "#555" }}>
              Current photo: {existingPhoto}
            </div>
          )}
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
          {loading ? "Saving..." : "Save Changes"}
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

export default EditAccount;
