import RippleBackground from './components/RippleBackground'
import Hero from './components/Hero'
import StatsSection from './components/StatsSection'
import Features from './components/Features'
import GamesShowcase from './components/GamesShowcase'
import TechStack from './components/TechStack'
import CTA from './components/CTA'
import './App.css'

function App() {
  return (
    <div className="home-page">
      <RippleBackground />
      <Hero />
      <StatsSection />
      <Features />
      <GamesShowcase />
      <TechStack />
      <CTA />
    </div>
  )
}

export default App
