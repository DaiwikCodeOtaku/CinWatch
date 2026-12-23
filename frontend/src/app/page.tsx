'use client'

import { useEffect, useRef, useState } from 'react'

type Movie = { movieId: number; title: string; genres: string }
type Recommendation = Movie & { similarity: number }
const API = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000'

function genreList(value: string) { return value.split('|').filter((genre) => genre && genre !== '(no genres listed)') }

export default function Home() {
  const [query, setQuery] = useState('')
  const [matches, setMatches] = useState<Movie[]>([])
  const [selected, setSelected] = useState<Movie | null>(null)
  const [recommendations, setRecommendations] = useState<Recommendation[]>([])
  const [searching, setSearching] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [searchError, setSearchError] = useState('')
  const requestRef = useRef(0)

  useEffect(() => {
    if (query.trim().length < 2 || selected?.title === query) { setMatches([]); setSearchError(''); return }
    const controller = new AbortController()
    const timer = setTimeout(async () => {
      setSearching(true); setSearchError('')
      try {
        const response = await fetch(`${API}/api/movies/search?q=${encodeURIComponent(query.trim())}`, { signal: controller.signal })
        if (!response.ok) throw new Error('Movie search is unavailable. Check that the backend is running.')
        setMatches(await response.json())
      } catch (err) { if (!controller.signal.aborted) setSearchError(err instanceof Error ? err.message : 'Search failed.') }
      finally { if (!controller.signal.aborted) setSearching(false) }
    }, 250)
    return () => { clearTimeout(timer); controller.abort() }
  }, [query, selected])

  async function choose(movie: Movie) {
    const request = ++requestRef.current
    setSelected(movie); setQuery(movie.title); setMatches([]); setRecommendations([]); setError(''); setLoading(true)
    try {
      const response = await fetch(`${API}/api/movies/${movie.movieId}/recommendations`)
      if (!response.ok) throw new Error(response.status === 404 ? 'That movie could not be found.' : 'Recommendations are unavailable. Check that the backend is running.')
      const data: Recommendation[] = await response.json()
      if (request === requestRef.current) setRecommendations(data)
    } catch (err) { if (request === requestRef.current) setError(err instanceof Error ? err.message : 'Could not load recommendations.') }
    finally { if (request === requestRef.current) setLoading(false) }
  }

  function reset() { requestRef.current++; setQuery(''); setSelected(null); setMatches([]); setRecommendations([]); setError(''); setLoading(false) }

  return <main>
    <div className="ambient ambient-one"/><div className="ambient ambient-two"/>
    <nav className="nav"><button className="brand" onClick={reset} aria-label="CinWatch home"><span className="brand-mark">C</span> cinwatch</button><span className="nav-note">A little closer to movie night</span></nav>
    <section className="hero">
      <div className="eyebrow"><span className="eyebrow-line"/> YOUR PERSONAL FILM FINDER</div>
      <h1>Discover Your Next<br/><em>Favourite Movie</em></h1>
      <p className="intro">Start with a film you love. Find a few more worth staying up for.</p>
      <div className="search-wrap">
        <div className="search-box"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5"/></svg><input value={query} onChange={(e) => { setQuery(e.target.value); setSelected(null) }} placeholder="Search for a movie…" aria-label="Search for a movie" onKeyDown={(e) => { if (e.key === 'Escape') setMatches([]) }}/>{searching && <span className="spinner small"/>}{query && <button className="clear" onClick={reset} aria-label="Clear search">×</button>}</div>
        {matches.length > 0 && <div className="dropdown">{matches.map((movie) => <button key={movie.movieId} className="result" onClick={() => choose(movie)}><span className="result-icon">▶</span><span className="result-copy"><strong>{movie.title}</strong><small>{genreList(movie.genres).join(' · ') || 'Genre not listed'}</small></span><span className="result-arrow">↗</span></button>)}</div>}
        {searchError && <p className="inline-error">{searchError}</p>}
        {query.trim().length >= 2 && !searching && !searchError && matches.length === 0 && !selected && <div className="dropdown empty-search">No matching movies found. Try another title.</div>}
        {query.trim().length === 1 && !selected && <p className="search-hint">Type at least 2 characters to search</p>}
      </div>
      <div className="hero-foot"><span>9,742 films</span><i/> <span>One good pick at a time</span></div>
    </section>

    {(loading || error || (selected && recommendations.length > 0)) && <section className="results-section" aria-live="polite">
      <div className="section-head"><div><div className="section-kicker">THE DOUBLE FEATURE</div><h2>{selected ? <>Because you liked <em>{selected.title}</em></> : 'Finding your next watch'}</h2></div>{selected && <span className="count">10 recommendations</span>}</div>
      {loading && <div className="loading-state"><span className="spinner"/><span>Finding films with a similar feel…</span></div>}
      {error && <div className="message error-message"><span>!</span>{error}</div>}
      {!loading && recommendations.length > 0 && <div className="movie-grid">{recommendations.map((movie, index) => <article className="movie-card" key={movie.movieId} style={{ animationDelay: `${index * 35}ms` }}><div className="card-top"><span className="film-icon">✳</span><span className="match"><span className="match-dot"/>{Math.round(movie.similarity * 100)}% match</span></div><div className="card-body"><div className="card-index">PICK {String(index + 1).padStart(2, '0')}</div><h3>{movie.title}</h3><div className="tags">{genreList(movie.genres).slice(0, 4).map((genre) => <span className="tag" key={genre}>{genre}</span>)}</div></div><div className="similarity"><span>SIMILARITY</span><div className="score-track"><i style={{ width: `${Math.max(0, Math.min(100, movie.similarity * 100))}%` }}/></div><strong>{(movie.similarity * 100).toFixed(1)}<small>%</small></strong></div></article>)}</div>}
    </section>}
    {!selected && <section className="note"><span className="note-star">✳</span><span>Powered by your taste, a little movie magic, and the MovieLens collection.</span></section>}
    <footer><span>cinwatch <b>·</b> for the love of the next film</span><span>MADE FOR MOVIE NIGHTS <i>✳</i></span></footer>
  </main>
}
