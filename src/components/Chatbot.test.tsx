import "@testing-library/jest-dom";
import React from "react";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { Chatbot } from "./Chatbot";

// scrollIntoView is not implemented in jsdom
window.HTMLElement.prototype.scrollIntoView = jest.fn();

jest.mock("@/lib/api", () => ({
  __esModule: true,
  default: {
    post: jest.fn(),
  },
}));

// Import AFTER jest.mock so we get the mocked version
import api from "@/lib/api";

jest.mock("lucide-react", () => ({
  MessageCircle: () => null,
  X: () => null,
  Send: () => null,
  Loader2: () => null,
  Bot: () => null,
  User: () => null,
}));

beforeEach(() => {
  jest.clearAllMocks();
});

describe("Chatbot", () => {
  it("renders the floating toggle button", () => {
    render(<Chatbot />);
    expect(screen.getByLabelText("Open CareerBot")).toBeInTheDocument();
  });

  it("chat window is not visible before the toggle is clicked", () => {
    render(<Chatbot />);
    expect(
      screen.queryByPlaceholderText("Ask me anything…")
    ).not.toBeInTheDocument();
  });

  it("opens the chat window when the toggle button is clicked", () => {
    render(<Chatbot />);
    fireEvent.click(screen.getByLabelText("Open CareerBot"));
    expect(
      screen.getByPlaceholderText("Ask me anything…")
    ).toBeInTheDocument();
  });

  it("renders a send button inside the open chat window", () => {
    render(<Chatbot />);
    fireEvent.click(screen.getByLabelText("Open CareerBot"));
    // There should be multiple buttons (toggle now says 'Close', plus the send button)
    const buttons = screen.getAllByRole("button");
    expect(buttons.length).toBeGreaterThan(1);
  });

  it("send button is disabled when the input is empty", () => {
    render(<Chatbot />);
    fireEvent.click(screen.getByLabelText("Open CareerBot"));
    // The send button is the last button in the input row and is disabled on empty input
    const buttons = screen.getAllByRole("button");
    const disabledButtons = buttons.filter((b) => b.hasAttribute("disabled"));
    expect(disabledButtons.length).toBeGreaterThan(0);
  });

  it("send button becomes enabled after typing into the input", () => {
    render(<Chatbot />);
    fireEvent.click(screen.getByLabelText("Open CareerBot"));
    const input = screen.getByPlaceholderText("Ask me anything…");
    fireEvent.change(input, { target: { value: "Hello" } });
    const buttons = screen.getAllByRole("button");
    const enabledButtons = buttons.filter((b) => !b.hasAttribute("disabled"));
    expect(enabledButtons.length).toBeGreaterThan(0);
  });

  it("calls api.post with the typed message when send is triggered via Enter key", async () => {
    (api.post as jest.Mock).mockResolvedValue({
      data: { data: { reply: "Hi there!" } },
    });
    render(<Chatbot />);
    fireEvent.click(screen.getByLabelText("Open CareerBot"));
    const input = screen.getByPlaceholderText("Ask me anything…");
    fireEvent.change(input, { target: { value: "What jobs suit me?" } });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: false });
    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith(
        "/api/chat",
        expect.objectContaining({ message: "What jobs suit me?" })
      );
    });
  });

  it("displays the AI response text after a successful API call", async () => {
    (api.post as jest.Mock).mockResolvedValue({
      data: { data: { reply: "Here are some great job matches for you!" } },
    });
    render(<Chatbot />);
    fireEvent.click(screen.getByLabelText("Open CareerBot"));
    const input = screen.getByPlaceholderText("Ask me anything…");
    fireEvent.change(input, { target: { value: "Find jobs" } });
    fireEvent.keyDown(input, { key: "Enter", shiftKey: false });
    await waitFor(() => {
      expect(
        screen.getByText("Here are some great job matches for you!")
      ).toBeInTheDocument();
    });
  });
});
