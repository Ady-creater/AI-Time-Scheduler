import { useEffect, useState } from "react";
import AuthForm from "./components/AuthForm.jsx";
import ProfileForm from "./components/ProfileForm.jsx";
import HealthCard from "./components/HealthCard.jsx";
import ScheduleTimeline from "./components/ScheduleTimeline.jsx";
import ModifyBar from "./components/ModifyBar.jsx";
import { detectHealth } from "./health.js";
import {
  generateSchedule,
<<<<<<< HEAD
  getAccessToken,
  getCurrentUser,
  getSavedProfile,
  getSavedSchedule,
  getScheduleSummary,
  logoutUser,
  reviseSchedule,
=======
  reviseSchedule,
  getScheduleSummary
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
} from "./api.js";

const STAGES = { PROFILE: "profile", SCHEDULE: "schedule" };

export default function App() {
  const [user, setUser] = useState(null);
  const [authChecking, setAuthChecking] = useState(Boolean(getAccessToken()));
  const [stage, setStage] = useState(STAGES.PROFILE);
  const [profile, setProfile] = useState(null);
  const [health, setHealth] = useState({ bmi: null, status: null });
  const [schedule, setSchedule] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [summary, setSummary] = useState(null);
<<<<<<< HEAD

  async function loadAuthenticatedState() {
    setError(null);
    setAuthChecking(true);
    try {
      const me = await getCurrentUser();
      setUser(me);

      const [savedProfile, savedSchedule] = await Promise.all([
        getSavedProfile().catch(() => null),
        getSavedSchedule().catch(() => []),
      ]);

      if (savedProfile) {
        setProfile(savedProfile);
        if (savedProfile.height && savedProfile.weight) {
          setHealth(detectHealth(savedProfile.height, savedProfile.weight));
        }
      }

      if (Array.isArray(savedSchedule) && savedSchedule.length > 0) {
        setSchedule(savedSchedule);
        setStage(STAGES.SCHEDULE);
      } else {
        setSchedule([]);
        setStage(STAGES.PROFILE);
      }
    } catch {
      logoutUser();
      setUser(null);
    } finally {
      setAuthChecking(false);
    }
  }

  useEffect(() => {
    if (getAccessToken()) {
      loadAuthenticatedState();
    }
  }, []);

  function handleLogout() {
    logoutUser();
    setUser(null);
    setProfile(null);
    setHealth({ bmi: null, status: null });
    setSchedule([]);
    setSummary(null);
    setStage(STAGES.PROFILE);
    setError(null);
  }

=======
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
  async function handleProfileSubmit(submittedProfile) {
    setError(null);
    setSummary(null);
    setLoading(true);
    const computedHealth = detectHealth(
      submittedProfile.height,
      submittedProfile.weight
    );
    setProfile(submittedProfile);
    setHealth(computedHealth);

    try {
      const result = await generateSchedule(submittedProfile, computedHealth);
      setSchedule(result);
      setStage(STAGES.SCHEDULE);
    } catch (err) {
      if (err.status === 401) {
        handleLogout();
        setError("Your session expired. Please sign in again.");
      } else {
        setError(
          `Couldn't reach the scheduling agent. Is the backend running? (${err.message})`
        );
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleModify(message) {
    setError(null);
    setSummary(null);
    setLoading(true);
    try {
      const updated = await reviseSchedule(message, schedule);
      setSchedule(updated);
    } catch (err) {
      if (err.status === 401) {
        handleLogout();
        setError("Your session expired. Please sign in again.");
      } else {
        setError(`Couldn't apply that change. (${err.message})`);
      }
    } finally {
      setLoading(false);
    }
  }
<<<<<<< HEAD

  async function handleSummary() {
    setError(null);
    try {
      const result = await getScheduleSummary(schedule);
      setSummary(result);
    } catch (err) {
      if (err.status === 401) {
        handleLogout();
        setError("Your session expired. Please sign in again.");
      } else {
        setError("Could not generate schedule summary.");
      }
    }
  }

=======
  async function handleSummary() {
  try {
    const result = await getScheduleSummary(schedule);
    setSummary(result);
  } catch (err) {
    setError("Could not generate schedule summary.");
  }
}
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
  return (
    <div className="page">
      <header className="page__header">
        <div className="page__header-row">
          <div>
            <p className="page__eyebrow">A day, planned once, kept for 21</p>
            <h1>Daybook</h1>
          </div>

          {user && (
            <div className="user-bar">
              <span>Signed in as <strong>{user.username}</strong></span>
              {stage === STAGES.SCHEDULE && (
                <button
                  type="button"
                  className="btn-link"
                  onClick={() => {
                    setSummary(null);
                    setStage(STAGES.PROFILE);
                  }}
                >
                  New schedule
                </button>
              )}
              <button type="button" className="btn-link" onClick={handleLogout}>
                Sign out
              </button>
            </div>
          )}
        </div>
      </header>

      {error && <div className="banner banner--error">{error}</div>}

      {authChecking ? (
        <section className="panel">
          <p className="loading-text">Checking your session…</p>
        </section>
      ) : !user ? (
        <section className="panel">
          <AuthForm onAuthenticated={loadAuthenticatedState} />
        </section>
      ) : stage === STAGES.PROFILE ? (
        <section className="panel">
          <ProfileForm onSubmit={handleProfileSubmit} submitting={loading} />
        </section>
      ) : (
        <section className="panel panel--wide">
          <HealthCard bmi={health.bmi} status={health.status} />
          {loading && schedule.length === 0 ? (
            <p className="loading-text">Drafting your day…</p>
          ) : (
            <ScheduleTimeline schedule={schedule} />
          )}
          <div className="summary-section">
<<<<<<< HEAD
            <button
              type="button"
              className="btn-secondary"
              onClick={handleSummary}
            >
              Generate Daily Summary
            </button>

            {summary && (
              <div className="summary-card">
                <h2>Daily Schedule Summary</h2>
                <p>Total Tasks: {summary.total_tasks}</p>
                <p>Total Hours: {summary.total_hours}</p>
                <p>Longest Task: {summary.longest_task}</p>
              </div>
            )}
          </div>
=======
  <button onClick={handleSummary}>
    Generate Daily Summary
  </button>

  {summary && (
    <div className="summary-card">
      <h2>Daily Schedule Summary</h2>
      <p>Total Tasks: {summary.total_tasks}</p>
      <p>Total Hours: {summary.total_hours}</p>
      <p>Longest Task: {summary.longest_task}</p>
    </div>
  )}
</div>
>>>>>>> e6f5cfc99c4a1143b6a364a6c25fa01a451ecbed
          <ModifyBar onSubmit={handleModify} submitting={loading} />
        </section>
      )}
    </div>
  );
}
