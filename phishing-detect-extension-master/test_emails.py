import requests
import json

def test_email(email_text):
    """Test an email for phishing detection"""
    response = requests.post(
        'http://127.0.0.1:5123/classify_email',
        json={'text': email_text}
    )
    result = response.json()
    print("\nTesting email:")
    print("-" * 60)
    print(email_text)
    print("-" * 60)
    if 'error' in result:
        print(f"Error: {result['error']}")
        return result
        
    print(f"Result: {'PHISHING' if result['label'] == 'phishing' else 'SAFE'}")
    print(f"Confidence: {result['score']*100:.1f}%")
    if 'status' in result:
        print(f"Status: {result['status']}")
    return result

# Test cases
print("Testing different types of phishing emails...\n")

# 1. Bank Account Alert
test_email("""
URGENT: Your account has been suspended
Dear Valued Customer,

We have detected unusual activity on your account. Your account has been temporarily suspended for security reasons. Click here to verify your identity: http://secure-bank-verify.com

If you do not verify within 24 hours, your account will be permanently closed.

Best regards,
Security Team
""")

# 2. Prize Winner
test_email("""
Congratulations! You've Won $1,000,000
Dear Lucky Winner,

You have been selected as the winner of our monthly lottery. To claim your prize of $1,000,000, please provide your:
- Full name
- Bank account number
- Social security number
- Copy of your ID

Reply immediately to claim@prize-dept.com

Best regards,
International Lottery Commission
""")

# 3. IT Department
test_email("""
ACTION REQUIRED: Update Your Email Password
Dear Employee,

The IT department is performing a security upgrade. You must verify your email account immediately by clicking this link: http://mail-system-verify.net/login.php

Your email will be disabled if you don't respond within 2 hours.

IT Support Team
""")

# 4. Legitimate Email (for comparison)
test_email("""
Team Meeting - Tuesday 10 AM
Hi everyone,

Just a reminder about our weekly team meeting tomorrow at 10 AM in the main conference room. We'll be discussing the Q3 project timeline and resource allocation.

Please bring your project updates.

Best regards,
Sarah Johnson
Project Manager
""")
