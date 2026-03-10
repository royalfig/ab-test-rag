# Frontend Architecture - Stock RAG Demo

## Component Architecture

### Single-Page Application (SPA)
The frontend is a minimal, focused React SPA built with Vite:

```
App.jsx (275 lines)
├── State Management (6 pieces of state)
├── Effects (2 useEffect hooks)
├── Event Handlers (1 async handler)
├── Helper Functions (2 color mappers)
└── JSX Structure (divided into 3 main sections)
```

## State Management

### State Variables
```javascript
sessionId       // UUID string - initialized on page load
variant         // String - A/B test variant (semantic|keyword|hybrid)
messages        // Array - Chat history with message objects
inputValue      // String - Current input field content
isLoading       // Boolean - API call in progress
messagesEndRef  // Ref - Auto-scroll to bottom target
```

### State Flow
```
App Component Initialize
  ↓
Generate sessionId (crypto.randomUUID)
Assign random variant for demo
  ↓
User types message
  ↓
User clicks Send
  ↓
sendMessage() handler
  ├─ Add user message to state
  ├─ Clear input
  ├─ Set loading = true
  ├─ POST to /api/chat
  ├─ Parse response
  ├─ Add assistant message to state
  └─ Set loading = false
```

## Component Layout Structure

```
┌─────────────────────────────────────────┐
│  Stock RAG Demo Header                   │
├───────────┬─────────────────────────────┤
│           │                              │
│ Sidebar   │  Chat Messages Area          │
│ Panel     │  (scrollable)                │
│           │  - User messages (blue)      │
│ • Session │  - Assistant messages (dark) │
│   ID      │  - With strategy badges      │
│ • Variant │  - With latency              │
│ • Links   │  - With sources              │
│           │                              │
│           ├─────────────────────────────┤
│           │ Input Form (bottom)          │
│           │ [Input Field] [Send Button]  │
└───────────┴─────────────────────────────┘
```

## Message Object Structure

### User Message
```javascript
{
  id: timestamp,
  role: 'user',
  content: 'user typed text',
  timestamp: Date object
}
```

### Assistant Message
```javascript
{
  id: timestamp + 1,
  role: 'assistant',
  content: 'response text from backend',
  strategy: 'semantic|keyword|hybrid',
  sources: ['source1.pdf', 'source2.txt'],
  latency: milliseconds,
  timestamp: Date object
}
```

## API Integration

### Request Cycle
```
Form Submit
  ↓
startTime = Date.now()
  ↓
fetch('/api/chat', {
  method: 'POST',
  body: { message, session_id }
})
  ↓
endTime = Date.now()
latency = endTime - startTime
  ↓
Parse JSON response
  ↓
Create message object with response data
  ↓
Update messages state
```

### Request/Response Contract

**Request:**
```json
{
  "message": "What is Tesla's stock price?",
  "session_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Response Success:**
```json
{
  "response": "Based on the latest data...",
  "strategy": "semantic",
  "sources": ["Q4_earnings.pdf", "market_news.txt"],
  "latency": 245
}
```

**Error Handling:**
- Network error → Display "Backend is not running" message
- HTTP error → Display error status
- JSON parse error → Display generic error

## Styling Architecture

### Tailwind CSS Integration
```
tailwind.config.js
├── Custom colors (dark-bg, dark-card, etc)
├── Animation keyframes (fade-in, slide-up)
└── Theme extensions
```

### Color System
```
Neutral Colors:
  Dark Background:  #0a0a0a (bg-dark-bg)
  Dark Cards:       #1a1a1a (bg-dark-card)
  Dark Borders:     #2a2a2a (border-dark-border)
  Text:             #e5e5e5 (gray-200)

Strategy Colors (Badges):
  Semantic:         #3b82f6 (blue-500)
  Keyword:          #10b981 (green-500)
  Hybrid:           #a78bfa (purple-500)

Interaction:
  Primary Action:   #3b82f6 (blue-600)
  Hover:            #1d4ed8 (blue-700)
```

### CSS Organization
```
index.css
├── Tailwind imports
├── Global resets
├── Custom scrollbar styling
└── Base typography

App.css
├── Animation delays
└── Component-specific tweaks
```

## Data Flow Diagram

```
┌──────────────┐
│  User Input  │
└──────┬───────┘
       │
       v
   ┌──────────────────────┐
   │  sendMessage Handler │
   │  (async function)    │
   └──────┬───────────────┘
          │
          ├─→ Add user message to state
          │
          ├─→ Clear input field
          │
          ├─→ Set loading = true
          │
          ├─→ POST /api/chat
          │   ├─ Send message + session_id
          │   └─ Measure latency
          │
          ├─→ Parse response
          │
          ├─→ Create assistant message object
          │
          ├─→ Add to messages state
          │
          └─→ Set loading = false
               │
               v
         ┌──────────────┐
         │  Re-render   │
         │  component   │
         └──────┬───────┘
                │
                └─→ Auto-scroll effect
                    └─→ Scroll to latest message
```

## Event Handling

### Form Submission
```javascript
<form onSubmit={sendMessage}>
  
1. Prevent default form submission
2. Validate input (trim, check if loading)
3. Extract message text
4. Call sendMessage async handler
```

### Input Changes
```javascript
<input onChange={(e) => setInputValue(e.target.value)}>

Updates state on each keystroke
```

### Button Disable State
```javascript
<button disabled={isLoading || !inputValue.trim() || !sessionId}>
  Shows "..." when loading
  Disabled when waiting for response
```

## Performance Optimizations

### Render Efficiency
- Messages array is mapped directly (keys = unique IDs)
- useRef for message scroll target (no inline function)
- No unnecessary state updates
- Component only re-renders on state change

### Scroll Performance
- smooth behavior uses CSS (efficient)
- useEffect dependency array optimized
- Ref-based scroll target (no DOM query)

### Network Optimization
- POST body is JSON (compact)
- No polling or repeated requests
- Error response handled inline (no retries)

## Security Considerations

### Input Validation
- User input trimmed before sending
- Session ID is UUID (server-generated)
- No XSS vectors (content rendered as text, not HTML)

### API Communication
- Uses HTTPS in production (proxy configured)
- No sensitive data in request body
- Response data validated before display

### Error Handling
- Errors shown to user but not exposed in UI
- Console logs for debugging only
- No server errors exposed to client

## Accessibility

### ARIA & Semantic HTML
- Form uses proper `<form>` element
- Input has label context
- Buttons have clear purpose
- Text content readable by screen readers

### Keyboard Navigation
- Form submission with Enter key
- Tab navigation through form controls
- Focus states visible (blue ring)

### Color Contrast
- Text on dark background: sufficient contrast
- Badge text readable on colored backgrounds
- No color-only information (badges have text)

## Browser Compatibility

### Supported Features
- `crypto.randomUUID()` - Modern API (99%+ browsers)
- Fetch API - Universal support
- CSS Grid & Flexbox - Full support
- ES6+ Syntax - With Vite transpilation

### Fallbacks
- Graceful error if backend unavailable
- Responsive design works on all screen sizes

## Build Process

### Development
```
npm run dev
  ↓
Vite dev server starts
  ↓
HMR (Hot Module Replacement) enabled
  ↓
Changes auto-reload in browser
```

### Production
```
npm run build
  ↓
Vite build process
  ├─ Minify JS/CSS
  ├─ Tree-shake unused code
  ├─ Generate source maps
  └─ Output to dist/
```

### Output Size
- HTML: 0.49 KB
- CSS: 14.30 KB (3.75 KB gzipped)
- JS: 199.37 KB (62.67 KB gzipped)
- Total: ~66 KB gzipped (very lean)

## Future Enhancements

### Feature Additions
- Message editing
- Delete message function
- Clear chat history
- Copy to clipboard
- Search messages
- Export conversation

### UX Improvements
- Theme toggle (light/dark)
- Markdown rendering in responses
- Code syntax highlighting
- Message reactions/ratings
- Typing indicator

### Performance
- Virtual scrolling for large histories
- Message caching (localStorage)
- Image lazy loading
- Service Worker for offline

### Analytics
- Track variant performance
- Measure strategy effectiveness
- Monitor latency distribution
- User engagement metrics

## Testing Considerations

### Unit Tests
- `sendMessage()` handler
- `getStrategyColor()` mapping
- Message object creation

### Integration Tests
- Form submission flow
- API request/response handling
- State management flow
- Error handling paths

### E2E Tests
- Full chat workflow
- Session persistence
- Variant assignment
- Strategy badge display

## Deployment

### Static Hosting
```
dist/ → S3/CloudFront
       → Netlify
       → Vercel
       → GitHub Pages
```

### Docker
```dockerfile
FROM node:18
WORKDIR /app
COPY . .
RUN npm install && npm run build
# Serve dist/ with nginx/http-server
```

### Environment Variables
```
VITE_API_URL=http://localhost:8000  # Backend URL
VITE_APP_NAME=Stock RAG Demo
VITE_ENVIRONMENT=development
```

