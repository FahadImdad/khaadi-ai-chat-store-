import React, { useEffect, useRef, useState } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { HeroSection } from './components/HeroSection';
import { ChatMessage } from './components/chat/ChatMessage';
import { ChatInput } from './components/chat/ChatInput';
import { CartWidget } from './components/cart/CartWidget';
import { CartProvider } from './contexts/CartContext';
import { CheckoutForm } from './components/checkout/CheckoutForm';
import { CheckoutSuccess } from './components/checkout/CheckoutSuccess';

import { useChat } from './hooks/useChat';
import logo from './assets/logo.png';

import './index.css';

const ChatInterface = () => {
  const { messages, isTyping, sendMessage, handleAction, askAboutProduct } = useChat();
  const chatEndRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, isTyping]);

  return (
    <div className="max-w-7xl mx-auto bg-white shadow-xl rounded-2xl border border-stone-100/50 overflow-hidden flex flex-col min-h-[85vh]">
      {/* Header with Centered Logo */}
      <div className="bg-white py-6 text-center border-b border-stone-200 relative">
        <img src={logo} alt="Khaadi Logo" className="h-12 mx-auto" />
      </div>

      {/* Chat Content */}
      <div className="p-6 space-y-6 flex-1 overflow-y-auto">
        {messages.map((msg) => (
          <ChatMessage key={msg.id} message={msg} onAction={handleAction} onAskAbout={askAboutProduct} />
        ))}
        <div ref={chatEndRef} />
      </div>

      {/* Input */}
      <ChatInput onSendMessage={sendMessage} disabled={isTyping} />
    </div>
  );
};

function App() {
  const [showChat, setShowChat] = useState(false);

  return (
    <Router>
      <CartProvider>
        <div className="min-h-screen bg-gradient-to-br from-orange-50 to-pink-50 py-12 px-4 sm:px-6 lg:px-8">
          <CartWidget />
          <Routes>
            <Route path="/checkout" element={<CheckoutForm />} />
            <Route path="/checkout/success" element={<CheckoutSuccess />} />
            <Route
              path="/"
              element={
                showChat ? (
                  <ChatInterface />
                ) : (
                  <HeroSection onStartChat={() => setShowChat(true)} />
                )
              }
            />
          </Routes>
        </div>
      </CartProvider>
    </Router>
  );
}

export default App;
