# Stripe Payments Setup Guide

This guide explains how to configure and use Stripe payments with TelefantasyBot.

## 1. Create a Stripe Account
- Go to [https://dashboard.stripe.com/register](https://dashboard.stripe.com/register) and create an account.
- Complete the onboarding and verification process.

## 2. Get Your API Keys
- In the Stripe dashboard, go to **Developers > API keys**.
- Copy your **Secret key** and **Publishable key**.
- In **Developers > Webhooks**, create a new webhook endpoint (see below).

## 3. Configure Environment Variables
Edit your `.env` file with the following:

```
STRIPE_SECRET_KEY=sk_live_...
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

- The webhook secret is provided after you create a webhook endpoint in Stripe.

## 4. Set Up Webhook Endpoint
- In Stripe dashboard, go to **Developers > Webhooks**.
- Click **Add endpoint**.
- Set the endpoint URL to:
  - `https://<your-domain-or-ngrok>/api/stripe` (or the path your API exposes)
- Select events to send (recommended: `checkout.session.completed`, `payment_intent.succeeded`, `payment_intent.payment_failed`).
- After creation, copy the **Signing secret** and set it as `STRIPE_WEBHOOK_SECRET` in your `.env`.

## 5. Test Payments (Optional)
- Use Stripe's test mode and test cards to simulate payments.
- See [Stripe test cards](https://stripe.com/docs/testing) for details.

## 6. Production Checklist
- Use **live** keys in production, **test** keys in development.
- Ensure your webhook endpoint is HTTPS and publicly accessible.
- Monitor Stripe dashboard for payment activity and errors.

## 7. Troubleshooting
- Check logs for webhook errors.
- Ensure your `.env` values match those in the Stripe dashboard.
- Webhook endpoint must be reachable from Stripe (use ngrok for local dev).

---

For more details, see the [Stripe docs](https://stripe.com/docs/).
