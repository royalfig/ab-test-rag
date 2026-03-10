# Complete Code Listing - Stock RAG Demo Frontend

## File: src/App.jsx (275 lines)

The main React component that implements the entire chat interface.

Key sections:
1. State initialization (lines 1-12)
2. useEffect for session setup (lines 15-22)
3. useEffect for auto-scroll (lines 24-27)
4. sendMessage async handler (lines 29-81)
5. Helper functions (lines 83-102)
6. JSX layout with sidebar (lines 104-275)

Features:
- Session ID generation with crypto.randomUUID()
- Message state management
- API integration with latency tracking
- Auto-scroll to latest message
- Loading state and error handling
- Color-coded strategy badges
- Responsive sidebar panel
- Form validation

## File: vite.config.js

Vite configuration with:
- React plugin
- Tailwind CSS plugin
- API proxy to localhost:8000
- HMR for development

## File: tailwind.config.js

Tailwind theme configuration:
- Custom colors (dark-bg, dark-card, dark-border)
- Animation keyframes (fade-in, slide-up)
- Extended theme colors for strategies

## File: src/index.css

Global styles:
- Tailwind imports
- HTML/body resets
- Custom scrollbar styling
- Base font configuration

## File: src/App.css

Component-specific styles:
- Animation delay helpers
- Root element sizing

## File: src/main.jsx

React entry point:
- Imports index.css
- Creates React root
- Renders App component

## File: index.html

HTML template:
- Imports main.jsx as module
- Sets viewport and charset
- Title: "Stock RAG Demo - GrowthBook A/B Testing"

## File: package.json

Dependencies:
- react: ^19.2.0
- react-dom: ^19.2.0

Dev Dependencies:
- vite: ^7.3.1
- @vitejs/plugin-react: ^5.1.1
- tailwindcss: ^4.2.1
- @tailwindcss/vite: ^4.2.1
- eslint + plugins

Scripts:
- dev: vite (start dev server)
- build: vite build (production build)
- lint: eslint . (check code quality)
- preview: vite preview (preview build)

## Architecture Overview

```
┌─────────────────────────────┐
│     index.html              │
└──────────────┬──────────────┘
               │
               v
┌─────────────────────────────┐
│     main.jsx                │
│ (React entry point)         │
└──────────────┬──────────────┘
               │
               v
┌─────────────────────────────┐
│     App.jsx (275 lines)     │
│                             │
│  State Management:          │
│  - sessionId (UUID)         │
│  - variant (A/B test)       │
│  - messages (array)         │
│  - inputValue (string)      │
│  - isLoading (boolean)      │
│  - messagesEndRef (ref)     │
│                             │
│  Effects:                   │
│  - Session initialization   │
│  - Auto-scroll to bottom    │
│                             │
│  Event Handlers:            │
│  - Form submission          │
│  - Input changes            │
│                             │
│  Render:                    │
│  - Sidebar panel (session)  │
│  - Chat messages            │
│  - Input form               │
└──────────────┬──────────────┘
               │
        ┌──────┴──────────┐
        v                 v
    ┌────────┐        ┌──────────┐
    │ Styles │        │ API      │
    │ (CSS)  │        │ (fetch)  │
    └────────┘        └──────────┘
```

## Component Tree

```
App (275 lines)
├── Header Section
│   ├── Title: "Stock RAG Demo"
│   └── Subtitle: "Powered by LangGraph + GrowthBook"
├── Sidebar Panel (w-72)
│   ├── Session ID Display
│   ├── A/B Variant Badge
│   │   ├── Color indicator
│   │   └── Variant text
│   ├── Resources Link
│   └── Demo Description
├── Main Chat Area (flex-1)
│   ├── Chat Header
│   ├── Messages Container (flex-1 overflow-y-auto)
│   │   ├── Empty State (if no messages)
│   │   ├── Message List (mapped)
│   │   │   ├── User Messages
│   │   │   │   └── Blue bubble (right-aligned)
│   │   │   └── Assistant Messages
│   │   │       ├── Strategy badge
│   │   │       ├── Latency indicator
│   │   │       ├── Response text
│   │   │       └── Sources list
│   │   ├── Loading Indicator (conditional)
│   │   └── Scroll Target (messagesEndRef)
│   └── Input Section
│       ├── Input Field
│       └── Send Button
```

## Message Data Model

### User Message Object
```javascript
{
  id: number,              // timestamp when created
  role: 'user',
  content: string,         // user's question
  timestamp: Date
}
```

### Assistant Message Object
```javascript
{
  id: number,              // timestamp + 1
  role: 'assistant',
  content: string,         // response from backend
  strategy: string,        // 'semantic' | 'keyword' | 'hybrid'
  sources: string[],       // list of document names
  latency: number,         // milliseconds
  timestamp: Date
}
```

## API Contract

### POST /api/chat

Request:
```json
{
  "message": "user question text",
  "session_id": "uuid-string"
}
```

Response (Success):
```json
{
  "response": "answer text",
  "strategy": "semantic|keyword|hybrid",
  "sources": ["doc1.pdf", "doc2.txt"],
  "latency": 150
}
```

Error Handling:
- Network error → "Backend is not running" message
- HTTP error → "API error: [status]" message
- Parse error → "Error: [message]" message

## Color Palette

### Theme Colors
```
bg-dark-bg       = #0a0a0a    (main background)
bg-dark-card     = #1a1a1a    (cards, sidebar)
border-dark-border = #2a2a2a  (borders, dividers)
```

### Strategy Colors
```
Semantic  = bg-blue-500   (#3b82f6)  / bg-blue-950   (#172554)
Keyword   = bg-green-500  (#10b981)  / bg-green-950  (#052e16)
Hybrid    = bg-purple-500 (#a78bfa)  / bg-purple-950 (#3f0f5c)
```

### Interactive
```
Primary Button     = bg-blue-600  (#2563eb)
Button Hover       = bg-blue-700  (#1d4ed8)
Button Disabled    = bg-gray-700  (#374151)
Focus Ring         = ring-blue-500 (#3b82f6)
```

## CSS Classes Used

### Layout
- `flex`, `flex-col`, `h-screen`, `w-full`
- `border-r`, `border-b`, `border-t`
- `p-6`, `px-8`, `py-4`

### Spacing
- `gap-3`, `gap-2`, `space-y-4`, `space-y-1`
- `mb-8`, `mt-auto`, `pt-6`

### Text
- `text-white`, `text-gray-200`, `text-gray-400`
- `text-lg`, `text-sm`, `text-xs`
- `font-semibold`, `font-medium`, `font-mono`

### Components
- `rounded-lg`, `rounded-br-none`, `rounded-bl-none`
- `overflow-y-auto`, `overflow-hidden`
- `disabled:opacity-50`, `disabled:cursor-not-allowed`

### Animations
- `animate-fade-in`, `animate-bounce`
- `transition-colors`
- `smooth` (scrollIntoView)

## Performance Metrics

- **Bundle Size**: 199.37 KB (62.67 KB gzipped)
- **CSS Size**: 14.30 KB (3.75 KB gzipped)
- **Build Time**: ~650ms
- **Initial Paint**: < 1s
- **Time to Interactive**: < 2s

## Browser Compatibility

- Chrome/Edge 90+
- Firefox 88+
- Safari 14+
- Mobile browsers (iOS Safari, Chrome Mobile)

Uses:
- ES6 modules
- async/await
- crypto.randomUUID()
- Fetch API
- CSS Grid/Flexbox
