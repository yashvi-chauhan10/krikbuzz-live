import "./globals.css";
export const metadata = { title: "Krikbuzz Live", description: "Feel every ball. Live every moment." };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <head><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito+Sans:wght@400;700&family=Orbitron:wght@700;900&family=Press+Start+2P&family=Space+Grotesk:wght@500;700&display=swap" /></head>
      <body>
        <div className="sky" aria-hidden="true">
          <svg className="sun" viewBox="0 0 16 16" shapeRendering="crispEdges">
            <path fill="#f57c3a" d="M7 0h2v2H7zM7 14h2v2H7zM0 7h2v2H0zM14 7h2v2h-2zM2 2h2v2H2zM12 2h2v2h-2zM2 12h2v2H2zM12 12h2v2h-2z" />
            <path fill="#ffd85c" d="M5 3h6v1h1v1h1v6h-1v1h-1v1H5v-1H4v-1H3V5h1V4h1z" />
            <path fill="#19354a" d="M6 6h1v2H6zM9 6h1v2H9zM5 9h1v1H5zM10 9h1v1h-1zM6 10h4v1H6z" />
          </svg>
          <i className="cloud c1" /><i className="cloud c2" /><i className="cloud c3" />
          <b className="bird">ᵛ ᵛ</b>
          <div className="meadow" />
        </div>
        {children}
      </body>
    </html>
  );
}
