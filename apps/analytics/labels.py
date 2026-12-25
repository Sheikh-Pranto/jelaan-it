"""Human-readable names for tracked buttons shown in the dashboard."""
BUTTON_LABELS = {
    "nav_home": "Navbar: Home",
    "nav_services": "Navbar: Services",
    "nav_about": "Navbar: About Us",
    "nav_contact": "Navbar: Contact Us",
    "hero_explore": "Hero: Explore Services",
    "hero_contact": "Hero: Contact Us",
    "whatsapp_float": "Floating WhatsApp button",
    "email_float": "Floating Email button",
    "contact_whatsapp": "Contact section: WhatsApp",
    "contact_phone": "Contact section: Phone",
    "contact_email": "Contact section: Email",
    "contact_care": "Contact section: Customer care",
    "service_whatsapp": "Service dialog: Ask on WhatsApp",
    "contact_form_sent": "Contact form submitted",
    "service_form_sent": "Service request submitted",
    "about_contact": "About page: Contact Us",
}


def pretty(label):
    return BUTTON_LABELS.get(label, label or "-")
