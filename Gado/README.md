# Gado Store - Premier E-Commerce Platform

A high-end, modern e-commerce solution built with Django, featuring a "Premier" UI/UX design, realtime administrative tools, and secure, localized authentication flows.

## 🌟 Key Features

### 🛍️ User Experience (Premier UI)
- **Advanced Hero Section**: Dynamic, animated landing page with glassmorphism effects and scroll-reveal animations.
- **Interactive Product Showcase**: "Quick View" modals, hover effects, and instant "Order" prompts.
- **Responsive Design**: Fully optimized for mobile, tablet, and desktop with a "mobile-first" approach.
- **Toast Notifications**: Modern, non-intrusive popup notifications for success/error messages (replacing native alerts).

### 🛡️ Secure Authentication
- **OTP Password Reset**: Secure, 3-step password recovery (Email/Phone -> OTP -> Reset) with duplicate-safe responses.
- **Localized Security**: Prominent Somali/English security warnings (e.g., *"FADLAN CIDNA HA LA WADAAGIN CODE-KAN"*) to prevent social engineering.
- **Registration Validation**: Real-time checks for existing emails and phone numbers with localized error messages (*"emailkan hore aya lo isticmalay"*).
- **Brute-Force Protection**: Account lockout mechanisms for repeated failed login attempts.

### 💼 Admin Dashboard (Realtime)
- **Live Order Feed**: Auto-updating order list that highlights new orders instantly without page reloads (AJAX polling).
- **Rich Email Notifications**: "Order Shipped" emails sent as comprehensive HTML receipts with inline product images and tracking details.
- **Sales Analytics**: Visual charts and receipt generation for order sharing.

## 🚀 Installation & Setup

1.  **Clone the Repository**
    ```bash
    git clone https://github.com/yourusername/gado-store.git
    cd gado-store
    ```

2.  **Create Virtual Environment**
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # Mac/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Configure Environment Variables**
    Create a `.env` file in the project root and add the following configuration:
    ```ini
    # Security
    SECRET_KEY=your-secret-key-here
    ASP_ENCRYPTION_KEY=your-encryption-key-here
    DEBUG=True

    # Email Configuration
    EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
    EMAIL_HOST=smtp.gmail.com
    EMAIL_PORT=587
    EMAIL_USE_TLS=True
    EMAIL_HOST_USER=your-email@gmail.com
    EMAIL_HOST_PASSWORD=your-email-app-password

    # AI Integration (Optional)
    # OPENAI_API_KEY=sk-...
    ```

5.  **Apply Migrations**
    ```bash
    python manage.py makemigrations
    python manage.py migrate
    ```

6.  **Create Superuser**
    ```bash
    python manage.py createsuperuser
    ```

7.  **Run Development Server**
    ```bash
    python manage.py runserver
    ```

## 📂 Project Structure

- **coreapp**: Main landing pages, authentication views, and base templates.
- **usersapp**: User management, profile logic, and authentication utilities.
- **adminapp**: Custom administrative dashboard, order management, and analytics.
- **ordersapp**: Order processing, cart logic, and checkout flows.
- **productapp**: Product catalog and inventory management.

## 🤝 Contributing

1.  Fork the project
2.  Create your feature branch (`git checkout -b feature/AmazingFeature`)
3.  Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4.  Push to the branch (`git push origin feature/AmazingFeature`)
5.  Open a Pull Request

---
**© 2026 Gado Store** | Built with Django & ❤️
