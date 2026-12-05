    import { fireEvent, render, screen } from "@testing-library/react";
    import { MemoryRouter } from "react-router-dom";
    import { beforeEach, describe, expect, it } from "vitest";
    import App from "./App";
    import { AuthProvider } from "./context/AuthContext.jsx";

    function renderApp(initialRoute = "/") {
    return render(
        <MemoryRouter initialEntries={[initialRoute]}>
        <AuthProvider>
            <App />
        </AuthProvider>
        </MemoryRouter>
    );
    }

    describe("Sprint 1 Auth & Protected Routes", () => {
    beforeEach(() => {
        localStorage.clear();
    });

    it("redirects unauthenticated users from /dashboard to /login", () => {
        renderApp("/dashboard");
        expect(
        screen.getByRole("heading", { name: /farmer login/i })
        ).toBeInTheDocument();
    });

    it("shows validation error on login when fields are empty", () => {
        renderApp("/login");
        fireEvent.submit(
        screen.getByRole("button", { name: /^login$/i }).closest("form")
        );
        expect(
        screen.getByText(/please enter both email and password/i)
        ).toBeInTheDocument();
    });

    it("shows validation error on register when passwords do not match", () => {
        renderApp("/register");

        fireEvent.change(screen.getByLabelText(/email/i), {
        target: { value: "farmer@example.com" },
        });
        fireEvent.change(screen.getByLabelText(/^password \*/i), {
        target: { value: "StrongPass@123" },
        });
        fireEvent.change(screen.getByLabelText(/confirm password/i), {
        target: { value: "DifferentPass@123" },
        });
        fireEvent.submit(
        screen.getByRole("button", { name: /register/i }).closest("form")
        );

        expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument();
    });
    });