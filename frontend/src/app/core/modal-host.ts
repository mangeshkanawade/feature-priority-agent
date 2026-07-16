import { NgComponentOutlet } from '@angular/common';
import { Component, HostListener, effect, inject } from '@angular/core';

import { ModalService } from './modal';

@Component({
  selector: 'app-modal-host',
  imports: [NgComponentOutlet],
  templateUrl: './modal-host.html',
})
export class ModalHost {
  protected readonly modal = inject(ModalService);

  constructor() {
    // The modal is a full-page takeover - without this, the page behind it
    // keeps its own scrollbar/scroll position, which reads as a second,
    // conflicting scroll region under the modal's own.
    effect(() => {
      document.body.style.overflow = this.modal.isOpen() ? 'hidden' : '';
    });
  }

  @HostListener('window:keydown.escape')
  onEscape(): void {
    if (this.modal.isOpen()) this.modal.close();
  }
}
