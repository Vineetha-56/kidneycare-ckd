-- =======================================================
-- Chronic Kidney Disease Prediction Database Schema
-- Academic Project: An Interpretable Machine Learning Framework
-- Authors: B. Jhansi Lakshmi, Kothuri Vineetha, et al.
-- =======================================================

CREATE DATABASE IF NOT EXISTS ckd_prediction_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE ckd_prediction_db;

-- 1. Users Table
CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    email VARCHAR(150) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(150) NOT NULL,
    role VARCHAR(50) DEFAULT 'Physician',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. Predictions Table
CREATE TABLE IF NOT EXISTS predictions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NULL,
    patient_id VARCHAR(50) NOT NULL,
    patient_name VARCHAR(150) NOT NULL,
    patient_age INT NOT NULL,
    patient_gender VARCHAR(20) NOT NULL,
    hemo DECIMAL(5,2) NOT NULL,
    sg DECIMAL(6,3) NOT NULL,
    htn VARCHAR(10) NOT NULL,
    additional_features JSON NULL,
    ckd_probability DECIMAL(6,4) NOT NULL,
    ckd_prediction INT NOT NULL,
    risk_level VARCHAR(50) NOT NULL,
    shap_contributions JSON NULL,
    notes TEXT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. Contact Messages Table
CREATE TABLE IF NOT EXISTS contacts (
    id INT AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL,
    organization VARCHAR(150) NULL,
    subject VARCHAR(200) NOT NULL,
    message TEXT NOT NULL,
    status VARCHAR(50) DEFAULT 'New',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
