# Stock RAG Demo Frontend

A modern React chat interface for demonstrating RAG (Retrieval-Augmented Generation) with GrowthBook A/B testing on stock data.

## Features

- **Modern Chat UI**: Clean, responsive interface similar to ChatGPT/Claude
- **Dark Theme**: Professional dark mode design with Tailwind CSS
- **RAG Strategy Visualization**: Color-coded badges showing which retrieval strategy was used:
  - Blue: Semantic search
  - Green: Keyword search
  - Purple: Hybrid approach
- **Performance Metrics**: Display response latency for each message
- **A/B Testing Demo**: Shows session ID and assigned test variant
- **Session Management**: Automatic session ID generation using `crypto.randomUUID()`
- **Source Attribution**: Display sources retrieved by the RAG system
- **Responsive Design**: Works on desktop and tablet screens

## Tech Stack

- **React 19** - UI framework
- **Vite** - Fast build tool and dev server
- **Tailwind CSS** - Utility-first styling
- **Shadcn/ui style** - Component design patterns (custom Tailwind implementation)

## Installation

```bash
cd frontend
npm install
```

## Development

Start the development server:

```bash
npm run dev
```

The app will be available at `http://localhost:5173`

### API Configuration

The frontend proxies API requests to `http://localhost:8000`. The backend should expose:

```
POST /api/chat
```

Expected request body:
```json
{
  "message": "user query",
  "session_id": "uuid"
}
```

Expected response:
```json
{
  "response": "assistant response text",
  "strategy": "semantic|keyword|hybrid",
  "sources": ["source1.pdf", "source2.txt"],
  "latency": 123
}
```

## Build

Create a production build:

```bash
npm run build
```

Output will be in the `dist/` directory.

## Project Structure

```
frontend/
├── src/
│   ├── App.jsx           # Main chat component
│   ├── App.css           # App-specific styles
│   ├── index.css         # Global styles and Tailwind imports
│   └── main.jsx          # React entry point
├── index.html            # HTML template
├── vite.config.js        # Vite configuration with API proxy
├── tailwind.config.js    # Tailwind CSS configuration
├── package.json          # Dependencies
└── README.md             # This file
```

## UI Components

### Main Layout
- **Sidebar Panel**: Displays session info, A/B test variant, and resources
- **Chat Header**: Title and subtitle
- **Message Area**: Scrollable chat history with animations
- **Input Area**: Message input and send button

### Message Types
- **User Messages**: Right-aligned blue bubbles
- **Assistant Messages**: Left-aligned dark bubbles with metadata
  - Strategy badge (semantic/keyword/hybrid)
  - Latency indicator
  - Sources list

## Color Scheme

- **Background**: `#0a0a0a` (dark)
- **Card/Surface**: `#1a1a1a` (slightly lighter)
- **Border**: `#2a2a2a` (subtle)
- **Strategy Colors**:
  - Semantic: Blue (`#3b82f6`)
  - Keyword: Green (`#10b981`)
  - Hybrid: Purple (`#a78bfa`)

## Keyboard Shortcuts

- `Enter` - Send message
- `Shift+Enter` - Line break in input (when implemented)

## Browser Support

- Chrome/Chromium (latest)
- Firefox (latest)
- Safari (latest)
- Edge (latest)

## Performance

- Lightweight bundle (~200KB gzipped)
- Smooth animations with CSS-based transitions
- Auto-scroll to latest messages
- Efficient re-renders with React hooks

## Future Enhancements

- Copy message to clipboard
- Edit sent messages
- Clear chat history
- Export conversation
- Dark/light theme toggle
- Message search
- Conversation history sidebar
