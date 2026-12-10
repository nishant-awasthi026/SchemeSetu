import { useCallback, useEffect, useRef, useState } from "react";
import Icon from "../common/Icon.jsx";
import SchemeCard from "./SchemeCard.jsx";
import "./SchemeCarousel.css";

export default function SchemeCarousel({ schemes, name, aiUsed, animate, activeId, onApply }) {
  const trackRef = useRef(null);
  const [edges, setEdges] = useState({ start: true, end: false });

  const measure = useCallback(() => {
    const track = trackRef.current;
    if (!track) return;
    setEdges({
      start: track.scrollLeft <= 4,
      end: track.scrollLeft + track.clientWidth >= track.scrollWidth - 4,
    });
  }, []);

  useEffect(() => {
    measure();
    window.addEventListener("resize", measure);
    return () => window.removeEventListener("resize", measure);
  }, [measure]);

  const scrollBy = (direction) => {
    const track = trackRef.current;
    track?.scrollBy({ left: direction * track.clientWidth * 0.85, behavior: "smooth" });
  };

  if (!schemes.length) {
    return (
      <div className="carousel-empty">
        <p>
          No scheme in the catalogue fits your details closely enough yet. Edit your details if something is wrong, or ask me
          about a specific scheme by name.
        </p>
      </div>
    );
  }

  return (
    <section className="carousel" aria-label="Your scheme matches">
      <div className="carousel-head">
        <div>
          <h2>{name ? `${name}, here are your matches` : "Your matches"}</h2>
          <p>
            {schemes.length} scheme{schemes.length > 1 ? "s" : ""}, sorted by how likely you are to qualify. Scroll sideways
            to see them all.
          </p>
        </div>
        <div className="carousel-nav">
          <button type="button" className="nav-btn" onClick={() => scrollBy(-1)} disabled={edges.start} aria-label="Previous schemes">
            <Icon name="left" />
          </button>
          <button type="button" className="nav-btn" onClick={() => scrollBy(1)} disabled={edges.end} aria-label="Next schemes">
            <Icon name="right" />
          </button>
        </div>
      </div>

      <div className="carousel-track" ref={trackRef} onScroll={measure} role="list" tabIndex={0} aria-label="Scheme cards, scroll sideways">
        {schemes.map((scheme, index) => (
          <div role="listitem" key={scheme.id} className="carousel-item">
            <SchemeCard
              scheme={scheme}
              active={scheme.id === activeId}
              animate={animate}
              delay={180 + index * 110}
              onApply={onApply}
            />
          </div>
        ))}
      </div>

      <p className="carousel-note">
        Match scores come from each scheme's published rules{aiUsed ? ", with AI reading the official pages" : ""}. Rules
        change, so confirm on the official site before you apply.
      </p>
    </section>
  );
}
