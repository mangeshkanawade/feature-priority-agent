import { Injectable, Type, signal } from '@angular/core';

@Injectable({ providedIn: 'root' })
export class ModalService {
  readonly isOpen = signal(false);
  readonly title = signal('');
  readonly component = signal<Type<unknown> | null>(null);

  open(component: Type<unknown>, title: string): void {
    this.component.set(component);
    this.title.set(title);
    this.isOpen.set(true);
  }

  close(): void {
    this.isOpen.set(false);
    this.component.set(null);
  }
}
