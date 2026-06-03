import ChatInterface from "@/components/chat/ChatInterface";

export default function Home() {
  return (
    <main className="flex h-screen flex-col items-center justify-center bg-gray-950 p-4">
      <div className="w-full max-w-2xl flex flex-col h-full max-h-[90vh]">
        <header className="mb-4 text-center">
          <h1 className="text-2xl font-bold tracking-tight">
            <span className="text-red-400">न्याय</span>
            <span className="text-white">-</span>
            <span className="text-blue-400">रक्षक</span>
          </h1>
          <p className="text-xs text-gray-400 mt-1">
            Emergency response · Traffic law · 22+ Indian languages
          </p>
        </header>
        <ChatInterface />
      </div>
    </main>
  );
}
