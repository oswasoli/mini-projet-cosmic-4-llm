import React, { useState, useEffect } from "react";
import api from "./api";
import "./Account.css";

function Account() {

    const [user, setUser] = useState(null);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(true);

    useEffect(() => {

        const fetchAccount = async () => {

            try {

                const response = await api.get("/account");

                setUser(response.data.user);
                setMessage(response.data.message);

            } catch (err) {

                setError(
                    err.response?.data?.error ||
                    "An unexpected error occurred."
                );

            } finally {

                setLoading(false);

            }
        };

        fetchAccount();

    }, []);

    if (loading) {
        return <p className="loading">Loading account...</p>;
    }

    if (error) {
        return (
            <div className="error-message">
                {error}
            </div>
        );
    }

    if (!user) {
        return <p>Account not found.</p>;
    }

    return (
        <div className="account-container">

            <h2>My Account Details</h2>

            {message && (
                <p className="success-message">
                    {message}
                </p>
            )}

            {user.photo && (
                <div className="profile-photo">
                    <img
                        src={
                            user.photo.startsWith("http")
                                ? user.photo
                                : `http://localhost:5000${user.photo}`
                        }
                        alt="Profile"
                    />
                </div>
            )}

            <div className="account-details">

                <p>
                    <strong>ID:</strong> {user.id}
                </p>

                <p>
                    <strong>Name:</strong> {user.name}
                </p>

                <p>
                    <strong>Username:</strong> {user.username}
                </p>

                <p>
                    <strong>Email:</strong> {user.email}
                </p>

                <p>
                    <strong>Date of Birth:</strong>{" "}
                    {user.date_birth || "Not provided"}
                </p>

            </div>

        </div>
    );
}

export default Account;
