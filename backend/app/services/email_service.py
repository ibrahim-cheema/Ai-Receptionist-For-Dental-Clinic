import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings

class EmailService:
    @staticmethod
    def send_email(to_email: str, subject: str, html_content: str) -> bool:
        if not settings.SMTP_USER or "your_email" in settings.SMTP_USER:
            print(f"[SMTP MOCK] Email would be sent to {to_email}. Subject: '{subject}'")
            return True
            
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
            msg["To"] = to_email
            
            part = MIMEText(html_content, "html")
            msg.attach(part)
            
            # Connect to SMTP server
            server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.sendmail(settings.SMTP_FROM_EMAIL, to_email, msg.as_string())
            server.quit()
            
            print(f"Email successfully sent to {to_email}")
            return True
        except Exception as e:
            print(f"Failed to send email to {to_email}: {e}")
            return False

    @classmethod
    def send_booking_confirmation(cls, to_email: str, customer_name: str, service_name: str, date_str: str, time_str: str) -> bool:
        subject = f"Appointment Confirmed: {service_name} at Bright Smile Dental Clinic"
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; padding: 20px; border-radius: 8px;">
                <div style="background-color: #4F46E5; padding: 20px; text-align: center; border-radius: 6px 6px 0 0;">
                    <h2 style="color: white; margin: 0;">Appointment Confirmed!</h2>
                </div>
                <div style="padding: 20px;">
                    <p>Dear {customer_name},</p>
                    <p>Your appointment has been successfully scheduled. Here are the details:</p>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
                        <tr style="background-color: #f9fafb;">
                            <td style="padding: 10px; font-weight: bold; border-bottom: 1px solid #eee;">Service</td>
                            <td style="padding: 10px; border-bottom: 1px solid #eee;">{service_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 10px; font-weight: bold; border-bottom: 1px solid #eee;">Date</td>
                            <td style="padding: 10px; border-bottom: 1px solid #eee;">{date_str}</td>
                        </tr>
                        <tr style="background-color: #f9fafb;">
                            <td style="padding: 10px; font-weight: bold; border-bottom: 1px solid #eee;">Time</td>
                            <td style="padding: 10px; border-bottom: 1px solid #eee;">{time_str}</td>
                        </tr>
                    </table>
                    <p>If you need to reschedule or cancel, please contact us or give us a call.</p>
                    <p>Thank you for choosing Bright Smile Dental Clinic!</p>
                    <br>
                    <p style="font-size: 0.9em; color: #666;">Warm regards,<br>The Smart Reception AI Team</p>
                </div>
            </body>
        </html>
        """
        return cls.send_email(to_email, subject, html)

    @classmethod
    def send_booking_cancellation(cls, to_email: str, customer_name: str, service_name: str, date_str: str, time_str: str) -> bool:
        subject = f"Appointment Cancelled: {service_name} at Bright Smile Dental Clinic"
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; padding: 20px; border-radius: 8px;">
                <div style="background-color: #EF4444; padding: 20px; text-align: center; border-radius: 6px 6px 0 0;">
                    <h2 style="color: white; margin: 0;">Appointment Cancelled</h2>
                </div>
                <div style="padding: 20px;">
                    <p>Dear {customer_name},</p>
                    <p>This email confirms that your appointment for <strong>{service_name}</strong> on <strong>{date_str}</strong> at <strong>{time_str}</strong> has been cancelled.</p>
                    <p>If this was a mistake, or if you would like to book a new slot, please call us back or schedule another slot online.</p>
                    <br>
                    <p style="font-size: 0.9em; color: #666;">Warm regards,<br>The Smart Reception AI Team</p>
                </div>
            </body>
        </html>
        """
        return cls.send_email(to_email, subject, html)

    @classmethod
    def send_booking_reminder(cls, to_email: str, customer_name: str, service_name: str, date_str: str, time_str: str) -> bool:
        subject = f"Appointment Reminder: {service_name} - Tomorrow!"
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; padding: 20px; border-radius: 8px;">
                <div style="background-color: #F59E0B; padding: 20px; text-align: center; border-radius: 6px 6px 0 0;">
                    <h2 style="color: white; margin: 0;">Appointment Reminder</h2>
                </div>
                <div style="padding: 20px;">
                    <p>Dear {customer_name},</p>
                    <p>This is a friendly reminder that you have an upcoming appointment scheduled for tomorrow:</p>
                    <table style="width: 100%; border-collapse: collapse; margin-bottom: 20px;">
                        <tr style="background-color: #f9fafb;">
                            <td style="padding: 10px; font-weight: bold; border-bottom: 1px solid #eee;">Service</td>
                            <td style="padding: 10px; border-bottom: 1px solid #eee;">{service_name}</td>
                        </tr>
                        <tr>
                            <td style="padding: 10px; font-weight: bold; border-bottom: 1px solid #eee;">Date</td>
                            <td style="padding: 10px; border-bottom: 1px solid #eee;">{date_str}</td>
                        </tr>
                        <tr style="background-color: #f9fafb;">
                            <td style="padding: 10px; font-weight: bold; border-bottom: 1px solid #eee;">Time</td>
                            <td style="padding: 10px; border-bottom: 1px solid #eee;">{time_str}</td>
                        </tr>
                    </table>
                    <p>Please arrive 10 minutes prior to your appointment time. We look forward to seeing you!</p>
                    <br>
                    <p style="font-size: 0.9em; color: #666;">Warm regards,<br>The Smart Reception AI Team</p>
                </div>
            </body>
        </html>
        """
        return cls.send_email(to_email, subject, html)

    @classmethod
    def send_thank_you(cls, to_email: str, customer_name: str, service_name: str) -> bool:
        subject = f"Thank you for visiting Bright Smile Dental Clinic"
        html = f"""
        <html>
            <body style="font-family: Arial, sans-serif; color: #333; line-height: 1.6; max-width: 600px; margin: 0 auto; border: 1px solid #e0e0e0; padding: 20px; border-radius: 8px;">
                <div style="background-color: #10B981; padding: 20px; text-align: center; border-radius: 6px 6px 0 0;">
                    <h2 style="color: white; margin: 0;">Thank You!</h2>
                </div>
                <div style="padding: 20px;">
                    <p>Dear {customer_name},</p>
                    <p>Thank you for visiting us recently for your <strong>{service_name}</strong> session. We hope your experience was pleasant and that you received excellent care.</p>
                    <p>Your feedback is very valuable to us. Please feel free to reply to this email with any suggestions or comments.</p>
                    <p>Wishing you great health, and we hope to see you again soon!</p>
                    <br>
                    <p style="font-size: 0.9em; color: #666;">Warm regards,<br>The Smart Reception AI Team</p>
                </div>
            </body>
        </html>
        """
        return cls.send_email(to_email, subject, html)
