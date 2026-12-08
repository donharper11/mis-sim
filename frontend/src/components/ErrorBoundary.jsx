/* eslint-disable react/prop-types */
import { Component } from "react";

// Last line of defence: if a page throws while rendering, show a calm message
// with a way forward instead of unmounting the whole app to a blank screen.
// Technical details go to the browser console only, never to the screen.
export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }

  static getDerivedStateFromError() {
    return { failed: true };
  }

  componentDidCatch(error, info) {
    console.error("Page failed to render", error, info?.componentStack);
  }

  componentDidUpdate(prevProps) {
    if (this.state.failed && prevProps.resetKey !== this.props.resetKey) this.setState({ failed: false });
  }

  render() {
    if (!this.state.failed) return this.props.children;
    return (
      <section className="page-problem" role="alert">
        <h2>This page could not be displayed</h2>
        <p>Something unexpected happened while showing this page. Your saved decisions are not affected.</p>
        <button type="button" className="btn-primary" onClick={() => window.location.reload()}>Reload page</button>
      </section>
    );
  }
}
