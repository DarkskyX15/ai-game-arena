import { useState, useEffect, useCallback } from 'react'

export function useTypewriter(
  texts: string[],
  typingSpeed = 60,
  deletingSpeed = 35,
  pauseDuration = 2000
) {
  const [displayText, setDisplayText] = useState('')
  const [textIndex, setTextIndex] = useState(0)
  const [charIndex, setCharIndex] = useState(0)
  const [isDeleting, setIsDeleting] = useState(false)
  const [isPaused, setIsPaused] = useState(false)

  const tick = useCallback(() => {
    if (isPaused) return

    const currentText = texts[textIndex]

    if (!isDeleting) {
      if (charIndex < currentText.length) {
        setDisplayText(currentText.slice(0, charIndex + 1))
        setCharIndex((prev) => prev + 1)
      } else {
        setIsPaused(true)
        setTimeout(() => {
          setIsPaused(false)
          setIsDeleting(true)
        }, pauseDuration)
      }
    } else {
      if (charIndex > 0) {
        setDisplayText(currentText.slice(0, charIndex - 1))
        setCharIndex((prev) => prev - 1)
      } else {
        setIsDeleting(false)
        setTextIndex((prev) => (prev + 1) % texts.length)
      }
    }
  }, [texts, textIndex, charIndex, isDeleting, isPaused, pauseDuration])

  useEffect(() => {
    const speed = isDeleting ? deletingSpeed : typingSpeed
    const timer = setTimeout(tick, isPaused ? 0 : speed)
    return () => clearTimeout(timer)
  }, [tick, typingSpeed, deletingSpeed, isPaused])

  return displayText
}
