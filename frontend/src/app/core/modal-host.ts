import { NgComponentOutlet } from '@angular/common';
import { Component, HostListener, inject } from '@angular/core';

import { ModalService } from './modal';

@Component({
  selector: 'app-modal-host',
  imports: [NgComponentOutlet],
  templateUrl: './modal-host.html',
})
export class ModalHost {
  protected readonly modal = inject(ModalService);

  @HostListener('window:keydown.escape')
  onEscape(): void {
    if (this.modal.isOpen()) this.modal.close();
  }
}
