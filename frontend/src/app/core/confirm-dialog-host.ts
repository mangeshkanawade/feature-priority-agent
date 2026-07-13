import { Component, HostListener, inject } from '@angular/core';

import { ConfirmDialogService } from './confirm-dialog';

@Component({
  selector: 'app-confirm-dialog-host',
  imports: [],
  templateUrl: './confirm-dialog-host.html',
})
export class ConfirmDialogHost {
  protected readonly dialog = inject(ConfirmDialogService);

  @HostListener('window:keydown.escape')
  onEscape(): void {
    if (this.dialog.isOpen()) this.dialog.respond(false);
  }
}
