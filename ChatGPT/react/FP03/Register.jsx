import React, { useState } from "react";
import api from "./api";
import "./Register.css";

function Register() {

    const [formData, setFormData] = useState({
        name: "",
        username: "",
        email: "",
        password: "",
        confirm_password: "",
        date_birth: ""
    });

    const [photo, setPhoto] = useState(null);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");
    const [createdEmail, setCreatedEmail] = useState("");
    const [loading, setLoading] = useState(false);

    const handleChange = (e) => {
        const { name, value } = e.target;

        setFormData({
            ...formData,
            [name]: value
        });
    };

    const handlePhotoChange = (e) => {
        setPhoto(e.target.files[0] || null);
    };

    const handleRegister = async (e) => {
        e.preventDefault();

        setMessage("");
        setError("");
        setCreatedEmail("");
        setLoading(true);

        try {
            const data = new FormData();

            Object.entries(formData).forEach(([key, value]) => {
                data.append(key, value);
            });

            if (photo) {
                data.append("photo", photo);
            }

            const response = await api.post(
                "/auth/register",
                data
            );

            setMessage(response.data.message);

            setCreatedEmail(response.data.user.email);

            setFormData({
                name: "",
                username: "",
                email: "",
                password: "",
                confirm_password: "",
                date_birth: ""
            });

            setPhoto(null);

            e.target.reset();

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred during registration."
            );

        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="register-container">

            <h2>Create an Account</h2>

            <form onSubmit={handleRegister}>

                <div className="form-group">
                    <label>Full Name</label>

                    <input
                        type="text"
                        name="name"
                        value={formData.name}
                        onChange={handleChange}
                        placeholder="Enter your full name"
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Username</label>

                    <input
                        type="text"
                        name="username"
                        value={formData.username}
                        onChange={handleChange}
                        placeholder="Enter your username"
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Email</label>

                    <input
                        type="email"
                        name="email"
                        value={formData.email}
                        onChange={handleChange}
                        placeholder="Enter your email"
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Password</label>

                    <input
                        type="password"
                        name="password"
                        value={formData.password}
                        onChange={handleChange}
                        placeholder="Enter your password"
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Confirm Password</label>

                    <input
                        type="password"
                        name="confirm_password"
                        value={formData.confirm_password}
                        onChange={handleChange}
                        placeholder="Confirm your password"
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Date of Birth</label>

                    <input
                        type="date"
                        name="date_birth"
                        value={formData.date_birth}
                        onChange={handleChange}
                        max={new Date().toISOString().split("T")[0]}
                        required
                    />
                </div>

                <div className="form-group">
                    <label>Profile Photo (PNG/JPEG, max 2 MB)</label>

                    <input
                        type="file"
                        accept="image/png,image/jpeg"
                        onChange={handlePhotoChange}
                    />
                </div>

                <button type="submit" disabled={loading}>
                    {loading ? "Registering..." : "Register"}
                </button>

            </form>

            {message && (
                <p className="success-message">
                    {message}
                </p>
            )}

            {createdEmail && (
                <p className="created-email">
                    Account created for: {createdEmail}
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

export default Register;
