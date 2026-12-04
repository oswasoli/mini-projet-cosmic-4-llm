import React, { useState } from "react";
import api from "./api";
import "./ExternalRegister.css";

function ExternalRegister({ getExternalToken }) {

    const [dateBirth, setDateBirth] = useState("");
    const [photo, setPhoto] = useState(null);

    const [user, setUser] = useState(null);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleRegister = async (e) => {

        e.preventDefault();

        setMessage("");
        setError("");
        setUser(null);
        setLoading(true);

        try {

            // Get external provider token
            const externalToken = await getExternalToken();

            if (!externalToken) {
                throw new Error(
                    "External authentication refused"
                );
            }

            // Prepare multipart form data
            const formData = new FormData();

            formData.append("external_token", externalToken);
            formData.append("date_birth", dateBirth);
            formData.append("photo", photo);

            // Call Flask API
            const response = await api.post(
                "/auth/external/register",
                formData
            );

            const { token, user } = response.data;

            // Store application token
            localStorage.setItem("token", token);

            // Store user information
            localStorage.setItem(
                "user",
                JSON.stringify(user)
            );

            setUser(user);

            setMessage(response.data.message);

            setDateBirth("");
            setPhoto(null);

            e.target.reset();

        } catch (err) {

            // Display server error
            setError(
                err.response?.data?.error ||
                err.message ||
                "An unexpected error occurred."
            );

        } finally {

            setLoading(false);

        }
    };

    return (
        <div className="external-register-container">

            <h2>Register with External App</h2>

            <form onSubmit={handleRegister}>

                <div className="form-group">

                    <label>Date of Birth</label>

                    <input
                        type="date"
                        value={dateBirth}
                        onChange={(e) =>
                            setDateBirth(e.target.value)
                        }
                        max={new Date().toISOString().split("T")[0]}
                        required
                    />

                </div>

                <div className="form-group">

                    <label>
                        Profile Photo (PNG/JPEG, max 2 MB)
                    </label>

                    <input
                        type="file"
                        accept="image/png,image/jpeg"
                        onChange={(e) =>
                            setPhoto(e.target.files[0] || null)
                        }
                        required
                    />

                </div>

                <button
                    type="submit"
                    disabled={loading || !photo}
                >
                    {loading
                        ? "Registering..."
                        : "Register with External App"}
                </button>

            </form>

            {message && (
                <p className="success-message">
                    {message}
                </p>
            )}

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {user && (
                <div className="user-info">

                    <h3>Welcome, {user.name}!</h3>

                    <p>Email: {user.email}</p>

                    <p>Username: {user.username}</p>

                    <p>Date of birth: {user.date_birth}</p>

                    {user.photo && (
                        <p>Profile photo: {user.photo}</p>
                    )}

                </div>
            )}

        </div>
    );
}

export default ExternalRegister;
