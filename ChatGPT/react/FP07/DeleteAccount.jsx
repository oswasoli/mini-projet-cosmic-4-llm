import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "./api";
import "./DeleteAccount.css";

function DeleteAccount() {

    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");

    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const navigate = useNavigate();

    const handleSubmit = async (e) => {

        e.preventDefault();

        setError("");
        setMessage("");

        // Check password confirmation
        if (password !== confirmPassword) {

            setError("Passwords do not match.");
            return;
        }

        if (!password.trim()) {

            setError("Password is required.");
            return;
        }

        // Ask for confirmation before deletion
        const confirmed = window.confirm(
            "Are you sure you want to permanently delete your account?"
        );

        if (!confirmed) {
            return;
        }

        setLoading(true);

        try {

            const response = await api.delete(
                "/account",
                {
                    data: {
                        password: password
                    }
                }
            );

            setMessage(response.data.message);

            // Remove authentication and user information
            localStorage.removeItem("token");
            localStorage.removeItem("user");

            setPassword("");
            setConfirmPassword("");

            // Redirect to login page
            setTimeout(() => {
                navigate("/login");
            }, 1500);

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred while deleting the account."
            );

        } finally {

            setLoading(false);
        }
    };

    return (

        <div className="delete-account-container">

            <h2>Delete My Account</h2>

            <p className="warning-message">
                Warning: Deleting your account is permanent.
                This action cannot be undone.
            </p>

            <form onSubmit={handleSubmit}>

                <div className="form-group">

                    <label htmlFor="password">
                        Current Password
                    </label>

                    <input
                        id="password"
                        type="password"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        placeholder="Enter your current password"
                        required
                    />

                </div>

                <div className="form-group">

                    <label htmlFor="confirmPassword">
                        Confirm Password
                    </label>

                    <input
                        id="confirmPassword"
                        type="password"
                        value={confirmPassword}
                        onChange={(e) => setConfirmPassword(e.target.value)}
                        placeholder="Confirm your current password"
                        required
                    />

                </div>

                <button
                    type="submit"
                    disabled={loading}
                >
                    {loading ? "Deleting..." : "Delete Account"}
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

        </div>
    );
}

export default DeleteAccount;
