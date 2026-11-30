"use client";
import { useEffect } from "react";
export default function LegacyApp() { useEffect(() => { if ("serviceWorker" in navigator) navigator.serviceWorker.register("/assets/sw.js"); }, []); return <iframe title="Read Bloom app" src="/assets/index.html" style={{ border: 0, width: "100vw", height: "100vh" }} />; }
