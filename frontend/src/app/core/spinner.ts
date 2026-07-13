import { Component, input } from '@angular/core';

@Component({
  selector: 'app-spinner',
  imports: [],
  templateUrl: './spinner.html',
})
export class Spinner {
  readonly size = input<'sm' | 'md' | 'lg'>('md');

  protected readonly sizeClasses: Record<'sm' | 'md' | 'lg', string> = {
    sm: 'h-3.5 w-3.5',
    md: 'h-4 w-4',
    lg: 'h-6 w-6',
  };
}
