import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';

export type JobStatus =
  | 'queued' | 'planning' | 'rendering' | 'narrating' | 'composing' | 'validating' | 'completed' | 'failed';

export interface StatusEvent { status: JobStatus; at: string; note: string; }

export interface VideoJob {
  id: string;
  query: string;
  topic_id: string | null;
  topic_title: string | null;
  status: JobStatus;
  progress: number;
  error_code: string | null;
  error_message: string | null;
  tts_engine: string | null;
  duration_s: number | null;
  created_at: string;
  updated_at: string;
  history: StatusEvent[];
  video_url: string | null;
  thumbnail_url: string | null;
}

export interface Topic { id: string; title: string; subject: string; example_query: string; }

@Injectable({ providedIn: 'root' })
export class VideoService {
  private http = inject(HttpClient);

  topics(): Observable<Topic[]> { return this.http.get<Topic[]>('/api/topics'); }
  list(): Observable<VideoJob[]> { return this.http.get<VideoJob[]>('/api/videos'); }
  create(query: string): Observable<VideoJob> { return this.http.post<VideoJob>('/api/videos', { query }); }
}
