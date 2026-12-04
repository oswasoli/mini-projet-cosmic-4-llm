import React, { useState } from "react";
import api from "./api";

function ExternalLogin({ getExternalToken }) {

    const [user, setUser] = useState(null);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);

    const handleExternalLogin = async () => {

        setMessage("");
        setError("");
        setLoading(true);

        try {

            // Get token from external provider
            const externalToken = await getExternalToken();

            if (!externalToken) {
                throw new Error("External authentication refused");
            }

            // Send external token to Flask API
            const response = await api.post(
                "/auth/external/login",
                {
                    external_token: externalToken
                }
            );

            const { token, user } = response.data;

            // Store application JWT
            localStorage.setItem("token", token);

            // Store user information
            localStorage.setItem("user", JSON.stringify(user));

            setUser(user);

            setMessage(response.data.message);

        } catch (err) {

            setError(
                err.response?.data?.error ||
                err.message ||
                "An unexpected error occurred."
            );

            setUser(null);

        } finally {

            setLoading(false);

        }
    };

    return (
        <div className="external-login-container">

            <h2>Login with External App</h2>

            <button
                type="button"
                onClick={handleExternalLogin}
                disabled={loading}
            >
                {loading
                    ? "Authenticating..."
                    : "Login with External App"}
            </button>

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

                    <p>
                        Username: {user.username}
                    </p>

                    <p>
                        Email: {user.email}
                    </p>

                    {user.photo && (
                        <img
                            src={user.photo}
                            alt="User profile"
                            width="100"
                        />
                    )}

                </div>
            )}

        </div>
    );
}

export default ExternalLogin;
