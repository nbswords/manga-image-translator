[中文说明](README_CN.md)

## Features

- 🖼️ Multi-image upload support (drag & drop, paste, file picker)
- 🔄 Real-time translation status updates
- 🚀 Server-side rendering
- ⚡️ Hot Module Replacement (HMR)
- 📦 Asset bundling and optimization
- 🔄 Data loading and mutations
- 🔒 TypeScript by default
- 🎉 TailwindCSS for styling
- 📖 [React Router docs](https://reactrouter.com/)

## Tech Stack

- **Framework**: React 18
- **Build Tool**: Vite
- **Styling**: TailwindCSS
- **Language**: TypeScript
- **Icons**: Iconify
- **State Management**: React Hooks
- **API Communication**: Fetch API with streaming support

## Getting Started

### Installation

Install the dependencies:

```bash
npm install
```

### Development

Prepare Fast API server at `http://127.0.0.1:8000/`
According to this repository:

https://github.com/zyddnys/manga-image-translator

Start the development server with HMR:

```bash
npm run dev
```

Your application will be available at `http://localhost:5173`.

## Building for Production

Create a production build:

```bash
npm run build
```

## Containers

The container setup (`Dockerfile`, `docker-compose.yml` and `docker-compose.debug.yml`) does not work yet: the image has no build step, and nothing forwards `/api` to the translation server. Use `npm run dev` instead.

## Image

<img src="docs/img/no_image.png" width=600 />

<img src="docs/img/present_image.png" width=600 />

## Backend Code

https://github.com/zyddnys/manga-image-translator
