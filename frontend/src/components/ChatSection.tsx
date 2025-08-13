import React, { useState } from 'react';
import { useChat } from '../hooks/useChat';
import { ChatMessage } from './chat/ChatMessage';
import { TypingIndicator } from './chat/TypingIndicator';
import { ChatInput } from './chat/ChatInput';
import { ContextDisplay } from './chat/ContextDisplay';

export const ChatSection: React.FC = () => {
  const {
    messages,
    isTyping,
    sendMessage,
    handleAction,
    chatContext,
    cart
  } = useChat();
  
  const [showContext, setShowContext] = useState(false);

  return (
    <section
      id="chat"
      className="min-h-screen flex flex-col justify-between bg-gradient-to-br from-orange-50 to-pink-50"
    >
      {/* Header */}
      <header className="bg-gradient-to-r from-orange-500 via-red-500 to-pink-500 text-white text-center py-6 px-4 font-bold text-2xl tracking-wide shadow-md z-10">
        🛍️ Khaadi AI Shopping Assistant
      </header>

      {/* Chat Window */}
      <main className="flex-1 overflow-y-auto px-4 py-6 sm:px-6 max-w-3xl mx-auto w-full space-y-6">
        {messages.map((message) => (
          <ChatMessage
            key={message.id}
            message={message}
            onAction={handleAction}
          />
        ))}
        {isTyping && <TypingIndicator />}
      </main>

      {/* Chat Input */}
      <footer className="border-t border-stone-200 bg-stone-50 px-4 py-4 shadow-inner">
        <div className="max-w-3xl mx-auto">
          <ChatInput onSendMessage={sendMessage} disabled={isTyping} />
        </div>
      </footer>
      
      {/* Context Display */}
      <ContextDisplay 
        context={chatContext}
        isVisible={showContext}
        onClose={() => setShowContext(false)}
      />
      
      {/* Context Toggle Button */}
      {chatContext.recent_products.length > 0 && (
        <button
          onClick={() => setShowContext(!showContext)}
          className="fixed bottom-4 right-4 bg-orange-500 hover:bg-orange-600 text-white rounded-full p-3 shadow-lg z-40"
          title="Show recent products"
        >
          📋
        </button>
      )}
      
      {/* Cart Info Button */}
      {cart.length > 0 && (
        <button
          onClick={() => sendMessage(`Show me my cart with ${cart.length} items`)}
          className="fixed bottom-4 left-4 bg-green-500 hover:bg-green-600 text-white rounded-full p-3 shadow-lg z-40"
          title={`Cart: ${cart.length} items`}
        >
          🛒
        </button>
      )}
    </section>
  );
};
