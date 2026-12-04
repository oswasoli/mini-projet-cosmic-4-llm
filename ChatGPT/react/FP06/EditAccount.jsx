import React, { useState, useEffect } from "react";
import api from "./api";
import "./EditAccount.css";

function EditAccount({ user }) {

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
    const [updatedUser, setUpdatedUser] = useState(null);
    const [loading, setLoading] = useState(false);

    // Pre-fill form using the user prop
    useEffect(() => {

        if (user) {

            setFormData({
                name: user.name || "",
                username: user.username || "",
                email: user.email || "",
                password: "",
                confirm_password: "",
                date_birth: user.date_birth
                    ? user.date_birth.split("T")[0]
                    : ""
            });

            setUpdatedUser(user);
        }

    }, [user]);

    // Handle text inputs
    const handleChange = (e) => {

        const { name, value } = e.target;

        setFormData((previousData) => ({
            ...previousData,
            [name]: value
        }));
    };

    // Handle photo upload
    const handlePhotoChange = (e) => {

        setPhoto(e.target.files[0] || null);
    };

    // Submit account update
    const handleSubmit = async (e) => {

        e.preventDefault();

        setMessage("");
        setError("");
        setLoading(true);

        try {

            const data = new FormData();

            Object.entries(formData).forEach(([key, value]) => {
                data.append(key, value);
            });

            if (photo) {
                data.append("photo", photo);
            }

            const response = await api.put(
                "/account",
                data
            );

            const updatedAccount = response.data.user;

            setUpdatedUser(updatedAccount);

            // Update stored user information
            localStorage.setItem(
                "user",
                JSON.stringify(updatedAccount)
            );

            setMessage(response.data.message);

            // Clear password fields after successful update
            setFormData((previousData) => ({
                ...previousData,
                password: "",
                confirm_password: ""
            }));

            setPhoto(null);

            e.target.reset();

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred while updating the account."
            );

        } finally {

            setLoading(false);
        }
    };

    return (

        <div className="edit-account-container">

            <h2>Edit My Account</h2>

            <form onSubmit={handleSubmit}>

                <div className="form-group">

                    <label>Full Name</label>

                    <input
                        type="text"
                        name="name"
                        value={formData.name}
                        onChange={handleChange}
                        placeholder="Enter your name"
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

                    <label>New Password</label>

                    <input
                        type="password"
                        name="password"
                        value={formData.password}
                        onChange={handleChange}
                        placeholder="Enter a new password"
                        required
                    />

                </div>

                <div className="form-group">

                    <label>Confirm New Password</label>

                    <input
                        type="password"
                        name="confirm_password"
                        value={formData.confirm_password}
                        onChange={handleChange}
                        placeholder="Confirm your new password"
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

                    {updatedUser?.photo && (
                        <div className="current-photo">
                            <p>Current photo:</p>

                            <img
                                src={
                                    updatedUser.photo.startsWith("http")
                                        ? updatedUser.photo
                                        : `http://localhost:5000${updatedUser.photo}`
                                }
                                alt="Current profile"
                            />
                        </div>
                    )}

                    <input
                        type="file"
                        accept="image/png,image/jpeg"
                        onChange={handlePhotoChange}
                    />

                </div>

                <button
                    type="submit"
                    disabled={loading}
                >
                    {loading ? "Updating..." : "Save Changes"}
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

            {updatedUser && (
                <div className="updated-info">

                    <h3>Updated Account</h3>

                    <p>
                        <strong>Name:</strong> {updatedUser.name}
                    </p>

                    <p>
                        <strong>Username:</strong> {updatedUser.username}
                    </p>

                    <p>
                        <strong>Email:</strong> {updatedUser.email}
                    </p>

                    <p>
                        <strong>Date of Birth:</strong> {updatedUser.date_birth}
                    </p>

                </div>
            )}

        </div>
    );
}

export default EditAccount;
