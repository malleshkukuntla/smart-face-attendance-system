export default function CameraView({ videoRef, active, message }) {
  return (
    <div className="cam">
      <video ref={videoRef} playsInline muted />
      {!active && <div className="overlay" style={{ top: 0, display: 'grid', placeItems: 'center', background: 'none' }}>Camera is off</div>}
      {message && <div className="overlay">{message}</div>}
    </div>
  );
}
