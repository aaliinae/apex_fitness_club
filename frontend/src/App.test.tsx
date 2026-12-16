import { cleanup, render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it } from 'vitest';
import App from './App';

afterEach(() => {
  localStorage.clear();
  cleanup();
});

describe('Apex registration flow', () => {
  it('opens the client registration form from sign-in', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: /create an account/i }));

    expect(screen.getByRole('heading', { name: /create your account/i })).toBeInTheDocument();
    expect(screen.getByLabelText(/first name/i)).toBeRequired();
    expect(screen.getByLabelText(/phone number/i)).toBeRequired();
  });

  it('returns to sign-in from registration', async () => {
    const user = userEvent.setup();
    render(<App />);

    await user.click(screen.getByRole('button', { name: /create an account/i }));
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(screen.getByRole('heading', { name: /welcome back/i })).toBeInTheDocument();
  });
});
